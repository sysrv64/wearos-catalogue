# SPDX-License-Identifier: Apache-2.0
"""Conservative WFF color-result proof; keep in sync with Awa ColorResultBindings."""
import re

_MAX_EXPRESSION = 16_384
_MAX_DEPTH = 32
_TOKEN = re.compile(r'\[CONFIGURATION\.[A-Za-z0-9_.-]+\]')
_COLOR_HEX = re.compile(r'#(?:[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})')
_COLOR_CALL = re.compile(r'(colorRgb|colorArgb)\(\s*([0-9,\s]+)\s*\)')
_INTEGER = re.compile(r'-?[0-9]{1,10}')


def _literal(value):
    if _COLOR_HEX.fullmatch(value):
        return True
    if len(value) > 2 and value[0] == value[-1] == '"' and _COLOR_HEX.fullmatch(value[1:-1]):
        return True
    if _INTEGER.fullmatch(value) and -2_147_483_648 <= int(value) <= 4_294_967_295:
        return True
    call = _COLOR_CALL.fullmatch(value)
    if not call:
        return False
    components = [part.strip() for part in call[2].split(',')]
    return (len(components) == (4 if call[1] == 'colorArgb' else 3)
            and all(part and re.fullmatch(r'[0-9]+', part) and len(part) <= 10
                    and 0 <= int(part) <= 255 for part in components))


def _structure(value):
    brackets = []
    quote = None
    escape = False
    question = colon = outer_close = -1
    pending = 0
    for index, char in enumerate(value):
        if quote is not None:
            if escape:
                escape = False
            elif char == '\\':
                escape = True
            elif char == quote:
                quote = None
            continue
        if char in ('"', "'"):
            quote = char
        elif char in ('(', '['):
            if len(brackets) == _MAX_DEPTH:
                return None
            brackets.append(char)
        elif char in (')', ']'):
            if not brackets or brackets.pop() != ('(' if char == ')' else '['):
                return None
            if not brackets and outer_close < 0:
                outer_close = index
        elif char == '?' and not brackets and colon < 0:
            if question < 0:
                question = index
            pending += 1
        elif char == ':' and not brackets and colon < 0:
            if pending <= 0:
                return None
            pending -= 1
            if not pending:
                colon = index
    if quote is not None or brackets or pending:
        return None
    return question, colon, outer_close


def _parse(expression, depth):
    if depth > _MAX_DEPTH:
        return None
    value = expression.strip()
    if _TOKEN.fullmatch(value):
        return [value]
    if _literal(value):
        return []
    structure = _structure(value)
    if structure is None:
        return None
    question, colon, outer_close = structure
    if value.startswith('(') and outer_close == len(value) - 1:
        return _parse(value[1:-1], depth + 1)
    if question <= 0 or colon <= question or colon == len(value) - 1 or not value[:question].strip():
        return None
    first = _parse(value[question+1:colon], depth + 1)
    if first is None:
        return None
    second = _parse(value[colon+1:], depth + 1)
    return None if second is None else first + second


def color_result_leaves(expression):
    """Prove complete color result leaves (never tokens used in predicates)."""
    if len(expression) > _MAX_EXPRESSION or not _TOKEN.search(expression):
        return []
    return _parse(expression, 0) or []
