"""Run 8-GPU online multi-turn agent GRPO (FSDP2 + LoRA) from a worker process."""

from pathlib import Path
import sys

import torch
from transformers import DataCollatorForSeq2Seq, Trainer, TrainingArguments

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dataset import build_dataset
from framework.dist import fsdp2_config, load_qwen4_lora, save_lora, setup_worker


class GRPOCollator:
    def __init__(self, tokenizer):
        self.base = DataCollatorForSeq2Seq(
            tokenizer=tokenizer, padding=True, label_pad_token_id=-100
        )

    def __call__(self, features):
        adv = torch.tensor([f["advantage"] for f in features], dtype=torch.float32)
        batch = self.base(
            [{k: v for k, v in f.items() if k != "advantage"} for f in features]
        )
        batch["advantage"] = adv
        return batch


class AgentGRPOTrainer(Trainer):
    def compute_loss(
        self, model, inputs, return_outputs=False, num_items_in_batch=None
    ):
        adv = inputs["advantage"][0]
        shift_y = inputs["labels"][0, 1:]
        pos = (shift_y != -100).nonzero(as_tuple=True)[0]
        logits = (
            model(
                input_ids=inputs["input_ids"],
                attention_mask=inputs["attention_mask"],
                logits_to_keep=pos,
            )
            .logits[0]
            .float()
        )
        logp = -torch.nn.functional.cross_entropy(
            logits, shift_y[pos], reduction="none"
        )
        ratio = torch.exp(logp - logp.detach())
        loss = (
            -(ratio * adv).sum()
            * self.accelerator.num_processes
            / (num_items_in_batch if num_items_in_batch is not None else pos.numel())
        )
        return (loss, None) if return_outputs else loss


def train_worker(rank, gpu_count, port, model_path, rollouts_dir, output_dir):
    setup_worker(rank, gpu_count, port)
    model, tokenizer = load_qwen4_lora(model_path)
    dataset = build_dataset(rollouts_dir, tokenizer, max_length=16384)
    args = TrainingArguments(
        output_dir=output_dir,
        num_train_epochs=1.0,
        per_device_train_batch_size=1,
        gradient_accumulation_steps=1,
        bf16=True,
        optim="adamw_torch",
        learning_rate=3e-5,
        max_grad_norm=1.0,
        logging_steps=1,
        save_strategy="no",
        report_to="none",
        remove_unused_columns=False,
        fsdp=True,
        fsdp_config=fsdp2_config(),
    )
    trainer = AgentGRPOTrainer(
        model=model,
        args=args,
        train_dataset=dataset,
        data_collator=GRPOCollator(tokenizer),
        processing_class=tokenizer,
    )
    trainer.train()
    save_lora(trainer.model, tokenizer, output_dir, rank)
