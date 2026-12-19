"""Checks that a manifest is a plain tree: no {} or [] nodes, no folded text, no anchors, tags or repeated keys."""

import yaml


def tree_style_problems(text: str) -> list[str]:
    """Returns one message per place where the file is not written as a plain block-style tree."""
    try:
        documents = list(yaml.compose_all(text, Loader=yaml.SafeLoader))
    except yaml.YAMLError as error:
        return [f"not valid YAML: {str(error).splitlines()[0]}"]
    if len(documents) != 1 or documents[0] is None:
        return ["a manifest holds exactly one YAML document"]
    problems = [f"line {event.start_mark.line + 1}: anchors and aliases are not allowed; write the value out"
                for event in yaml.parse(text, Loader=yaml.SafeLoader)
                if isinstance(event, yaml.AliasEvent) or getattr(event, "anchor", None)]
    walk(documents[0], "", problems, text)
    return problems


def where(node: yaml.Node) -> str:
    return f"line {node.start_mark.line + 1}"


def walk(node: yaml.Node, path: str, problems: list[str], text: str) -> None:
    here = path or "the document"
    if isinstance(node, yaml.MappingNode):
        if node.flow_style or not node.value:
            problems.append(f"{where(node)}: {here} is written with {{}}; write it as an indented tree, or leave the key out when empty")
        seen = set()
        for key, value in node.value:
            if not isinstance(key, yaml.ScalarNode):
                problems.append(f"{where(key)}: a key under {here} is not plain text")
                continue
            if key.value in seen:
                problems.append(f"{where(key)}: key '{key.value}' appears twice under {here}")
            seen.add(key.value)
            walk(value, f"{path}.{key.value}" if path else key.value, problems, text)
    elif isinstance(node, yaml.SequenceNode):
        if node.flow_style or not node.value:
            problems.append(f"{where(node)}: {here} is written with []; write one '- item' per line, or leave the key out when empty")
        for index, item in enumerate(node.value):
            walk(item, f"{path}[{index}]", problems, text)
    elif isinstance(node, yaml.ScalarNode):
        if node.tag not in ("tag:yaml.org,2002:str", "tag:yaml.org,2002:int", "tag:yaml.org,2002:bool"):
            problems.append(f"{where(node)}: {here} must be text, a whole number or true/false")
        if node.style == ">":
            problems.append(f"{where(node)}: {here} is folded text (>); use a literal block (|) so Markdown keeps its lines")
        elif "\n" in node.value and node.style != "|":
            problems.append(f"{where(node)}: {here} has line breaks but is not a literal block (|)")
