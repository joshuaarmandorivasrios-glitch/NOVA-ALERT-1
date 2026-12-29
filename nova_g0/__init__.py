"""Componentes experimentales G0 para el modelo generativo propio de Nova."""

from .attention import causal_attention, causal_attention_backward, causal_mask, stable_softmax
from .byte_tokenizer import ByteTokenizer
from .subword_tokenizer import SubwordTokenizer, TokenizerTrainingRecord
from .checkpoint import load_checkpoint, save_checkpoint
from .checkpoint_training import train_epochs_checkpointed
from .generation import generate
from .dialogue_data import (
    ApprovedDialogue, DialogueTrainingExample, build_dialogue_training_examples,
    load_approved_dialogues, to_training_arrays,
)
from .loss import next_token_cross_entropy, next_token_cross_entropy_with_gradient
from .model import TransformerConfig, TransformerG0
from .optimizer import Adam
from .training import evaluate_sequence_loss, train_sequence_steps, train_step
from .batching import train_batch_step, train_epochs
from .ops import gelu_backward, gelu_forward
from .ops import layer_norm_backward, layer_norm_forward, linear_backward, linear_forward

__all__ = [
    "Adam",
    "ApprovedDialogue",
    "DialogueTrainingExample",
    "build_dialogue_training_examples",
    "load_approved_dialogues",
    "to_training_arrays",
    "ByteTokenizer",
    "SubwordTokenizer",
    "TokenizerTrainingRecord",
    "load_checkpoint",
    "generate",
    "save_checkpoint",
    "train_epochs_checkpointed",
    "TransformerConfig",
    "TransformerG0",
    "causal_attention",
    "causal_attention_backward",
    "causal_mask",
    "next_token_cross_entropy",
    "next_token_cross_entropy_with_gradient",
    "gelu_backward",
    "gelu_forward",
    "layer_norm_backward",
    "layer_norm_forward",
    "linear_backward",
    "linear_forward",
    "stable_softmax",
    "train_step",
    "train_batch_step",
    "train_epochs",
    "train_sequence_steps",
    "evaluate_sequence_loss",
]
