"""
Data filtering and manipulation utilities for the web scraper.
Provides functions for deduplication, filtering, and data transformation.
"""

from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union


def dedupe(items: Sequence[Dict[str, Any]], key: Optional[Callable[[Dict[str, Any]], Any]] = None) -> List[Dict[str, Any]]:
    """
    Remove duplicate items from a sequence of dictionaries.

    Args:
        items: Sequence of dictionaries to deduplicate
        key: Optional function to extract comparison key from each item

    Returns:
        List of deduplicated dictionaries
    """
    seen = set()
    result = []

    for item in items:
        if key:
            item_key = key(item)
        else:
            # Default: use entire dict as key (convert to tuple of sorted items)
            item_key = tuple(sorted(item.items()))

        if item_key not in seen:
            seen.add(item_key)
            result.append(item)

    return result


def filter_by_predicate(items: Sequence[Dict[str, Any]], predicate: Callable[[Dict[str, Any]], bool]) -> List[Dict[str, Any]]:
    """
    Filter items using a predicate function.

    Args:
        items: Sequence of dictionaries to filter
        predicate: Function that returns True for items to keep

    Returns:
        List of filtered dictionaries
    """
    return [item for item in items if predicate(item)]


def map_fields(items: Sequence[Dict[str, Any]], mapping: Dict[str, str], drop_missing: bool = True) -> List[Dict[str, Any]]:
    """
    Map field names in a list of dictionaries.

    Args:
        items: Sequence of dictionaries to transform
        mapping: Dictionary mapping old field names to new field names
        drop_missing: If True, skip items that don't have required fields

    Returns:
        List of dictionaries with mapped field names
    """
    result = []

    for item in items:
        new_item = {}

        for old_key, new_key in mapping.items():
            if old_key in item:
                new_item[new_key] = item[old_key]
            elif not drop_missing:
                # If not dropping missing fields, set to None
                new_item[new_key] = None

        # Include any fields not in the mapping if not dropping missing
        if not drop_missing:
            for key, value in item.items():
                if key not in mapping:
                    new_item[key] = value

        result.append(new_item)

    return result


def take_first(items: Sequence[Any]) -> Optional[Any]:
    """
    Return the first item from a sequence, or None if empty.

    Args:
        items: Sequence to get first item from

    Returns:
        First item or None
    """
    return items[0] if items else None


def select_keys(d: Dict[str, Any], keys: Sequence[str]) -> Dict[str, Any]:
    """
    Select specific keys from a dictionary.

    Args:
        d: Dictionary to select from
        keys: Keys to select

    Returns:
        Dictionary with only the selected keys
    """
    return {key: d[key] for key in keys if key in d}


def filter_by_keys(items: Sequence[Dict[str, Any]], required_keys: Sequence[str]) -> List[Dict[str, Any]]:
    """
    Filter items that have all required keys.

    Args:
        items: Sequence of dictionaries to filter
        required_keys: Keys that must be present in each item

    Returns:
        List of dictionaries that have all required keys
    """
    return [item for item in items if all(key in item for key in required_keys)]


def filter_by_value(items: Sequence[Dict[str, Any]], key: str, value: Any) -> List[Dict[str, Any]]:
    """
    Filter items where a specific key has a specific value.

    Args:
        items: Sequence of dictionaries to filter
        key: Key to check
        value: Value to match

    Returns:
        List of dictionaries where key equals value
    """
    return [item for item in items if item.get(key) == value]


def sort_by_key(items: Sequence[Dict[str, Any]], key: str, reverse: bool = False) -> List[Dict[str, Any]]:
    """
    Sort items by a specific key.

    Args:
        items: Sequence of dictionaries to sort
        key: Key to sort by
        reverse: If True, sort in descending order

    Returns:
        Sorted list of dictionaries
    """
    return sorted(items, key=lambda x: x.get(key), reverse=reverse)


def group_by_key(items: Sequence[Dict[str, Any]], key: str) -> Dict[Any, List[Dict[str, Any]]]:
    """
    Group items by a specific key.

    Args:
        items: Sequence of dictionaries to group
        key: Key to group by

    Returns:
        Dictionary mapping key values to lists of items
    """
    groups = {}
    for item in items:
        group_key = item.get(key)
        if group_key not in groups:
            groups[group_key] = []
        groups[group_key].append(item)
    return groups


def apply_ad_filters(ads: Sequence[Any], filters: Dict[str, Any]) -> Tuple[Sequence[Any], Sequence[Any]]:
    """
    Apply dynamic filters to ad objects.

    Args:
        ads: Sequence of ad objects to filter
        filters: Dictionary of field -> conditions mappings

    Returns:
        Tuple of (passed_ads, filtered_out_ads)
    """
    if not filters:
        return ads, []

    passed, filtered_out = [], []

    for ad in ads:
        passes_all = True
        score = 0
        total_filters = sum(len(ops) for ops in filters.values())

        for field, conditions in filters.items():
            for operator, value in conditions.items():
                filter_func = create_ad_filter(field, operator, value)
                if filter_func(ad):
                    score += 1
                else:
                    passes_all = False
                    break

            if not passes_all:
                break

        # Set filter score on the ad object if it has the attribute
        if hasattr(ad, 'filter_score'):
            ad.filter_score = score / total_filters if total_filters > 0 else 1.0

        if passes_all:
            passed.append(ad)
        else:
            filtered_out.append(ad)

    return passed, filtered_out


def create_ad_filter(field: str, operator: str, value: Any) -> Callable[[Any], bool]:
    """
    Create a filter function for ad objects.

    Args:
        field: Field name to filter on
        operator: Filter operator (eq, ne, gt, lt, gte, lte, contains, not_contains, in, not_in)
        value: Value to compare against

    Returns:
        Filter function that takes an ad object and returns bool
    """

    def filter_func(ad: Any) -> bool:
        # Get the value from the ad object
        if hasattr(ad, 'get') and callable(ad.get):
            ad_value = ad.get(field)
        elif hasattr(ad, field):
            ad_value = getattr(ad, field)
        else:
            ad_value = None

        if ad_value is None:
            return False

        try:
            if operator == "eq":
                return ad_value == value
            elif operator == "ne":
                return ad_value != value
            elif operator == "gt":
                return float(ad_value) > float(value)
            elif operator == "lt":
                return float(ad_value) < float(value)
            elif operator == "gte":
                return float(ad_value) >= float(value)
            elif operator == "lte":
                return float(ad_value) <= float(value)
            elif operator == "contains":
                return str(value).lower() in str(ad_value).lower()
            elif operator == "not_contains":
                return str(value).lower() not in str(ad_value).lower()
            elif operator == "in":
                return ad_value in value
            elif operator == "not_in":
                return ad_value not in value
            else:
                return True
        except (ValueError, TypeError):
            return False

    return filter_func