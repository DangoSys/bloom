"""Train and save the model from a distributed worker."""

import os
from pathlib import Path

import torch
from trl import GRPOConfig, GRPOTrainer

from dataset import build_dataset
from score import score_answers


def train_worker(rank, gpu_count, port, model_path, steps):
    os.environ.update(
        MASTER_ADDR="127.0.0.1",
        MASTER_PORT=str(port),
        RANK=str(rank),
        LOCAL_RANK=str(rank),
        WORLD_SIZE=str(gpu_count),
        LOCAL_WORLD_SIZE=str(gpu_count),
    )
    torch.cuda.set_device(rank)
    dataset = build_dataset()
    config = GRPOConfig(
        output_dir=str(Path(__file__).resolve().parent / "output"),
        max_steps=steps,
        per_device_train_batch_size=1,
        gradient_accumulation_steps=2,
        num_generations=4,
        max_completion_length=24,
        chat_template_kwargs={"enable_thinking": False},
        temperature=1.0,
        beta=0.0,
        bf16=True,
        gradient_checkpointing=True,
        optim="adamw_torch",
        learning_rate=1e-6,
        logging_steps=1,
        save_strategy="no",
        report_to="none",
        deepspeed={
            "bf16": {"enabled": "auto"},
            "train_batch_size": "auto",
            "train_micro_batch_size_per_gpu": "auto",
            "gradient_accumulation_steps": "auto",
            "zero_optimization": {
                "stage": 3,
                "stage3_gather_16bit_weights_on_model_save": True,
            },
        },
    )
    trainer = GRPOTrainer(
        model=model_path,
        args=config,
        train_dataset=dataset,
        reward_funcs=score_answers,
    )
    trainer.train()
    trainer.save_model()
