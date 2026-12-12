"""Run 8-GPU offline trajectory SFT (FSDP2 + LoRA) from a worker process."""

from pathlib import Path
import sys

import torch
from transformers import DataCollatorForSeq2Seq, Trainer, TrainingArguments

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dataset import build_dataset
from framework.dist import fsdp2_config, load_qwen4_lora, save_lora, setup_worker


class MaskedTrainer(Trainer):
    def compute_loss(
        self, model, inputs, return_outputs=False, num_items_in_batch=None
    ):
        shift_y = inputs["labels"][0, 1:]
        pos = (shift_y != -100).nonzero(as_tuple=True)[0]
        logits = (
            model(
                **{k: v for k, v in inputs.items() if k != "labels"}, logits_to_keep=pos
            )
            .logits[0]
            .float()
        )
        loss = torch.nn.functional.cross_entropy(logits, shift_y[pos], reduction="sum")
        loss = (
            loss * self.accelerator.num_processes / num_items_in_batch
            if num_items_in_batch is not None
            else loss / pos.numel()
        )
        return (loss, None) if return_outputs else loss


def train_worker(rank, gpu_count, port, model_path, trace_path, output_dir):
    setup_worker(rank, gpu_count, port)
    model, tokenizer = load_qwen4_lora(model_path)
    dataset = build_dataset(trace_path, tokenizer, max_length=16384)
    args = TrainingArguments(
        output_dir=output_dir,
        num_train_epochs=3.0,
        per_device_train_batch_size=1,
        gradient_accumulation_steps=1,
        bf16=True,
        optim="adamw_torch",
        learning_rate=1.5e-4,
        warmup_steps=5,
        lr_scheduler_type="cosine",
        logging_steps=1,
        save_strategy="no",
        report_to="none",
        remove_unused_columns=False,
        fsdp=True,
        fsdp_config=fsdp2_config(),
    )
    collator = DataCollatorForSeq2Seq(
        tokenizer=tokenizer, padding=True, label_pad_token_id=-100
    )
    trainer = MaskedTrainer(
        model=model,
        args=args,
        train_dataset=dataset,
        data_collator=collator,
        processing_class=tokenizer,
    )
    trainer.train()
    save_lora(trainer.model, tokenizer, output_dir, rank)
