from typing import Callable, Any, List, Sequence, Dict, Optional, Mapping

from core.utils.filters import dedupe, filter_by_predicate, map_fields, take_first, select_keys
from core.utils.text_utils import is_blank
from core.utils.price_parser import parse_price
from core.utils.validators import is_url, is_in_choices, has_keys
from core.utils.url_utils import (
    get_domain,
    get_scheme,
    remove_fragment,
    remove_query,
    strip_trailing_slash,
)

class PipelineOrchestrator:
    """
    Orchestrates a sequence of pipeline steps/functions on input data.
    Useful for sequential data transformation or ETL flows.
    """

    def __init__(self, steps: Sequence[Callable[[Any], Any]] = None):
        """
        Args:
            steps: List of callables that take and return a data object (dict, list, etc.).
        """
        self.steps = list(steps) if steps else []

    def add_step(self, step: Callable[[Any], Any]) -> None:
        """Appends a pipeline step."""
        self.steps.append(step)

    def run(self, data: Any) -> Any:
        """
        Processes data sequentially through the pipeline steps.

        Args:
            data: The input data to process.

        Returns:
            The processed data after all steps.
        """
        for step in self.steps:
            data = step(data)
        return data

    def run_all(self, data_list: Sequence[Any]) -> List[Any]:
        """
        Processes a sequence of data objects through the pipeline.

        Args:
            data_list: Iterable of input data.

        Returns:
            List of processed data.
        """
        return [self.run(data) for data in data_list]

    @staticmethod
    def filter_items(
        items: Sequence[dict],
        predicate: Callable[[dict], bool]
    ) -> List[dict]:
        """Filters items using filter_by_predicate utility."""
        return filter_by_predicate(items, predicate)

    @staticmethod
    def dedupe_items(
        items: Sequence[dict], key: Callable[[dict], Any] = None
    ) -> List[dict]:
        """Deduplicates items using dedupe utility."""
        return dedupe(items, key=key)

    @staticmethod
    def map_fields(
        items: Sequence[dict], mapping: Dict[str, str], drop_missing: bool = True
    ) -> List[dict]:
        """Maps fields in a list of dicts using map_fields utility."""
        return map_fields(items, mapping, drop_missing)

    @staticmethod
    def select_keys(
        d: dict, keys: Sequence[str]
    ) -> dict:
        """Selects keys from a dictionary using select_keys utility."""
        return select_keys(d, keys)

    @staticmethod
    def is_url(s: Any) -> bool:
        return is_url(s)

    @staticmethod
    def is_blank(s: Optional[str]) -> bool:
        return is_blank(s)

    @staticmethod
    def is_in_choices(val: Any, choices: Sequence) -> bool:
        return is_in_choices(val, choices)

    @staticmethod
    def has_keys(d: Mapping, required: Sequence[str]) -> bool:
        return has_keys(d, required)

    @staticmethod
    def parse_price(price) -> Optional[float]:
        return parse_price(price)

    @staticmethod
    def get_domain(url: str) -> Optional[str]:
        return get_domain(url)

    @staticmethod
    def get_scheme(url: str) -> Optional[str]:
        return get_scheme(url)

    @staticmethod
    def remove_fragment(url: str) -> str:
        return remove_fragment(url)

    @staticmethod
    def remove_query(url: str) -> str:
        return remove_query(url)

    @staticmethod
    def strip_trailing_slash(url: str) -> str:
        return strip_trailing_slash(url)

    @staticmethod
    def take_first(items: Sequence[Any]) -> Optional[Any]:
        return take_first(items)

