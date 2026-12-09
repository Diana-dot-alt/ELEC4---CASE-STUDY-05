def flatten_report_sections(value):
    """Recursively flatten nested payroll report breakdown sections."""
    if isinstance(value, dict):
        flattened = {}
        for key, child in value.items():
            if isinstance(child, (dict, list)):
                nested = flatten_report_sections(child)
                if isinstance(nested, dict):
                    for nested_key, nested_value in nested.items():
                        flattened[f"{key}.{nested_key}"] = nested_value
                else:
                    flattened[key] = nested
            else:
                flattened[key] = child
        return flattened
    if isinstance(value, list):
        flattened_list = []
        for index, child in enumerate(value):
            nested = flatten_report_sections(child)
            flattened_list.append(nested)
        return flattened_list
    return value
