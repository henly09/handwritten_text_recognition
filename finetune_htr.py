import os
from datetime import datetime
import pandas as pd
from PIL import Image
import torch
from torch.utils.data import Dataset
from transformers import TrOCRProcessor, VisionEncoderDecoderModel, Seq2SeqTrainer, Seq2SeqTrainingArguments
import json
import evaluate

# 1. ENVIRONMENT CONFIGURATION & VRAM GUARDRAILS
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Using device: {device}")

# Check GPU availability
if torch.cuda.is_available():
    print(f"GPU: {torch.cuda.get_device_name(0)}")
    print(f"GPU Memory: {torch.cuda.get_device_properties(0).total_memory / 1e9:.2f} GB")
    torch.cuda.empty_cache()
else:
    print("WARNING: Running on CPU. Training will be slower.")

# Core Low-Compute Hyperparameters
BATCH_SIZE = 4 if torch.cuda.is_available() else 2
IMAGE_RESOLUTION = 384
EPOCHS = 5

# Use a versioned run directory
RUN_VERSION = datetime.now().strftime("v%Y.%m.%d_%H%M%S")
BASE_OUTPUT_DIR = "./final_custom_trocr_model"
VERSIONED_OUTPUT_DIR = os.path.join(BASE_OUTPUT_DIR, RUN_VERSION)
os.makedirs(VERSIONED_OUTPUT_DIR, exist_ok=True)

# Load the standard Character Error Rate (CER) metric
cer_metric = evaluate.load("cer")

# 2. CUSTOM DATASET LOADER
class HandWrittenDataset(Dataset):
    def __init__(self, csv_file, img_dir, processor, max_target_length=128):
        self.df = pd.read_csv(csv_file)
        self.img_dir = img_dir
        self.processor = processor
        self.max_target_length = max_target_length

    def __len__(self):
        return len(self.df)

    def __getitem__(self, idx):
        # Load image
        img_name = os.path.join(self.img_dir, self.df.iloc[idx]['file_name'])
        image = Image.open(img_name).convert("RGB")
        
        # Preprocess image
        pixel_values = self.processor(image, return_tensors="pt").pixel_values.squeeze()
        
        # Preprocess text
        text = self.df.iloc[idx]['text']
        labels = self.processor.tokenizer(text, 
                                          padding="max_length", 
                                          max_length=self.max_target_length, 
                                          truncation=True).input_ids
        
        # Replace padding token id with -100
        labels = [label if label != self.processor.tokenizer.pad_token_id else -100 for label in labels]

        return {"pixel_values": pixel_values, "labels": torch.tensor(labels)}

def compute_metrics(pred):
    labels_ids = pred.label_ids
    pred_ids = pred.predictions

    # Decode predictions
    pred_str = processor.batch_decode(pred_ids, skip_special_tokens=True)
    
    # Replace -100 with pad_token_id for decoding
    labels_ids[labels_ids == -100] = processor.tokenizer.pad_token_id
    label_str = processor.batch_decode(labels_ids, skip_special_tokens=True)

    # Compute CER
    cer = cer_metric.compute(predictions=pred_str, references=label_str)
    return {"cer": cer}

# 3. INITIALIZE MODEL & PROCESSOR
model_checkpoint = "microsoft/trocr-small-handwritten"
processor = TrOCRProcessor.from_pretrained(model_checkpoint)
model = VisionEncoderDecoderModel.from_pretrained(model_checkpoint)

# Move model to device
model.to(device)
print(f"Model moved to {device}")

# Configure model for generation
model.config.decoder_start_token_id = processor.tokenizer.cls_token_id
model.config.pad_token_id = processor.tokenizer.pad_token_id
model.config.vocab_size = model.config.decoder.vocab_size

# 4. INSTANTIATE DATASETS
train_dataset = HandWrittenDataset(csv_file="metadata/train_metadata.csv", 
                                   img_dir="data/train_crops", 
                                   processor=processor)
eval_dataset = HandWrittenDataset(csv_file="metadata/test_metadata.csv", 
                                  img_dir="data/test_crops", 
                                  processor=processor)

# 5. DEFINE TRAINING ARGUMENTS
training_args = Seq2SeqTrainingArguments(
    output_dir=VERSIONED_OUTPUT_DIR,
    per_device_train_batch_size=BATCH_SIZE,
    per_device_eval_batch_size=BATCH_SIZE,
    predict_with_generate=True,
    eval_strategy="epoch",
    save_strategy="epoch",
    learning_rate=5e-5,
    num_train_epochs=EPOCHS,
    logging_steps=10,
    fp16=torch.cuda.is_available(),
    dataloader_num_workers=0,  # Set to 0 for Windows
    report_to="none",
    gradient_accumulation_steps=1,
    warmup_steps=100,
    weight_decay=0.01,
    load_best_model_at_end=True,
    metric_for_best_model="cer",
    greater_is_better=False,
)

# 6. INITIALIZE TRAINING LOOP - FIXED: Removed tokenizer argument
trainer = Seq2SeqTrainer(
    model=model,
    args=training_args,
    train_dataset=train_dataset,
    eval_dataset=eval_dataset,
    compute_metrics=compute_metrics,
)

# 7. EXECUTE FINE-TUNING
print("--- Starting Fine-Tuning Execution ---")
print(f"Device: {device}")
print(f"Batch size: {BATCH_SIZE}")
print(f"Training samples: {len(train_dataset)}")
print(f"Evaluation samples: {len(eval_dataset)}")

train_result = trainer.train()

# Clear cache if using GPU
if torch.cuda.is_available():
    torch.cuda.empty_cache()

# Save training metrics
history = trainer.state.log_history
log_file_path = os.path.join(VERSIONED_OUTPUT_DIR, "training_metrics.json")
with open(log_file_path, "w") as f:
    json.dump(history, f, indent=4)

print(f"Training metrics saved to {log_file_path}!")

# Save evaluation results
evaluation_results = trainer.evaluate()
cer_history = [
    {
        "epoch": entry.get("epoch"),
        "eval_cer": entry.get("eval_cer"),
    }
    for entry in history
    if "eval_cer" in entry
]

cer_results_path = os.path.join(VERSIONED_OUTPUT_DIR, "cer_results.json")
with open(cer_results_path, "w") as f:
    json.dump(
        {
            "run_version": RUN_VERSION,
            "output_dir": VERSIONED_OUTPUT_DIR,
            "final_evaluation": evaluation_results,
            "cer_history": cer_history,
        },
        f,
        indent=4,
    )

print(f"CER results saved to {cer_results_path}!")

# 8. SAVE CHECKPOINT
model.save_pretrained(VERSIONED_OUTPUT_DIR)
processor.save_pretrained(VERSIONED_OUTPUT_DIR)
print(f"Model fine-tuned successfully and saved to {VERSIONED_OUTPUT_DIR}!")