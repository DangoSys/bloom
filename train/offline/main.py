"""Run 8-GPU offline trajectory SFT on collected Ball traces."""

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from train.framework import dist
from train.offline import dataset, trainer


def main():
    args = dist.parse_training_args(__doc__)
    examples = dataset.build_dataset(args.data_dir, args.model_dir)
    print(f"Encoded {len(examples)} training examples from {args.data_dir}.")
    if args.check_data:
        return
    dist.train_and_merge(
        trainer.train_worker, 8, args.model_dir, examples, args.output_dir
    )
    print(f"Training complete. Merged model saved to {args.output_dir}.")


if __name__ == "__main__":
    main()
