"""Centralized logging with :: joined error stacks."""

import logging
import traceback
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


def format_error_stack(e: Exception) -> str:
    """Format exception traceback using :: as separator."""
    tb_lines = traceback.format_exception(type(e), e, e.__traceback__)
    flat = "".join(tb_lines).strip().splitlines()
    return " :: ".join(line.strip() for line in flat if line.strip())
