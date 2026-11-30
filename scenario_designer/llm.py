"""Local Llama 3.1 8B Instruct, 4-bit NF4, wrapped as a LangChain chat model."""

from __future__ import annotations

from dataclasses import dataclass

DEFAULT_MODEL_ID = "meta-llama/Llama-3.1-8B-Instruct"
EOT_TOKEN = "<|eot_id|>"


@dataclass
class GenerationConfig:
    max_new_tokens: int = 3000
    temperature: float = 0.7
    top_p: float = 0.9
    repetition_penalty: float = 1.05


class StopOnToken:
    """Stopping criterion: stop when every sequence in the batch ends with token_id."""

    def __init__(self, token_id: int):
        self.token_id = token_id

    def __call__(self, input_ids, scores=None, **kwargs):
        return input_ids[:, -1] == self.token_id


def load_chat_model(model_id: str = DEFAULT_MODEL_ID, config: GenerationConfig | None = None, quantize: bool = True):
    """Load the model with transformers and wrap it for LangChain (needs the 'llm' extra)."""
    import torch
    from langchain_huggingface import ChatHuggingFace, HuggingFacePipeline
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, StoppingCriteriaList, pipeline

    config = config or GenerationConfig()
    tokenizer = AutoTokenizer.from_pretrained(model_id)
    quantization = None
    if quantize:
        quantization = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_quant_type="nf4",
        )
    model = AutoModelForCausalLM.from_pretrained(
        model_id, quantization_config=quantization, device_map="auto", torch_dtype="auto"
    )

    stopping = StoppingCriteriaList()
    eot_id = tokenizer.convert_tokens_to_ids(EOT_TOKEN)
    if eot_id is not None and eot_id != tokenizer.unk_token_id:
        stopping.append(StopOnToken(eot_id))

    pipe = pipeline(
        "text-generation",
        model=model,
        tokenizer=tokenizer,
        max_new_tokens=config.max_new_tokens,
        temperature=config.temperature,
        top_p=config.top_p,
        repetition_penalty=config.repetition_penalty,
        do_sample=True,
        stopping_criteria=stopping,
        return_full_text=False,  # only the generated continuation
    )
    llm = HuggingFacePipeline(pipeline=pipe, model_id=model_id)
    # ChatHuggingFace renders the messages with the tokenizer's chat template.
    return ChatHuggingFace(llm=llm, tokenizer=tokenizer, model_id=model_id)
