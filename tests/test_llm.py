import importlib.util
import unittest

from scenario_designer.llm import GenerationConfig, StopOnToken


class GenerationConfigTest(unittest.TestCase):
    def test_thesis_defaults(self):
        config = GenerationConfig()
        self.assertEqual(
            (config.max_new_tokens, config.temperature, config.top_p, config.repetition_penalty),
            (3000, 0.7, 0.9, 1.05),
        )


@unittest.skipUnless(importlib.util.find_spec("torch"), "torch not installed")
class StopOnTokenTest(unittest.TestCase):
    def test_returns_one_flag_per_sequence(self):
        import torch

        stop = StopOnToken(9)
        result = stop(torch.tensor([[1, 2, 9], [1, 9, 3]]))
        self.assertEqual(result.tolist(), [True, False])
