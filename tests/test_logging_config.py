import json
import logging
import unittest

from src.logging_config import JsonFormatter


class TestLoggingConfig(unittest.TestCase):

    def test_log_format_is_valid_json(self):
        record = logging.LogRecord(
            name="bellhaven",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg="pipeline_started",
            args=(),
            exc_info=None,
        )

        record.context = {
            "event": "pipeline_started",
            "run_id": "test-run",
        }

        formatter = JsonFormatter()
        result = formatter.format(record)
        parsed_result = json.loads(result)

        self.assertEqual(
            parsed_result["event"],
            "pipeline_started",
        )

        self.assertEqual(
            parsed_result["run_id"],
            "test-run",
        )


if __name__ == "__main__":
    unittest.main()