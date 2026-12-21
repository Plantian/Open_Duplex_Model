from collections import UserDict

from typing_cua.model_server import tokenize_messages


def test_chat_template_encoding_is_passed_as_named_model_inputs():
    class Encoding(UserDict):
        def to(self, device):
            assert device == "npu:0"
            return self

    class Tokenizer:
        def apply_chat_template(self, messages, **options):
            assert not options["tokenize"] and not options["enable_thinking"]
            return "rendered chat"

        def __call__(self, prompt, return_tensors):
            assert prompt == "rendered chat" and return_tensors == "pt"
            return Encoding(input_ids="ids", attention_mask="mask")

    encoded = tokenize_messages(Tokenizer(), [{"role": "user", "content": "test"}], "npu:0")
    assert dict(encoded) == {"input_ids": "ids", "attention_mask": "mask"}
