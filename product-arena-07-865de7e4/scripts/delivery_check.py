#!/usr/bin/env python3
"""Read-only delivery checks. Not a complete JSON Schema or semantic validator."""
import argparse
import json
from pathlib import Path

TYPES = {'object': dict, 'array': list, 'string': str, 'number': (int, float),
         'integer': int, 'boolean': bool, 'null': type(None)}
SUPPORTED = {'type', 'required', 'properties', 'items', 'enum', 'description', 'title', '$schema', 'additionalProperties'}


def check_schema(value, schema, path, errors, limits):
    if not isinstance(schema, dict):
        limits.append(path + ': contract is not a JSON Schema object; review manually')
        return
    for key in schema.keys() - SUPPORTED:
        limits.append(path + ': unchecked schema keyword ' + key)
    kind = schema.get('type')
    if kind is not None:
        kinds = kind if isinstance(kind, list) else [kind]
        if any(k not in TYPES for k in kinds):
            limits.append(path + ': unsupported type declaration')
        elif not any(isinstance(value, TYPES[k]) and not (isinstance(value, bool) and k in ('integer', 'number')) for k in kinds):
            errors.append(path + ': incorrect type, expected ' + str(kind))
            return
    if 'enum' in schema and value not in schema['enum']:
        errors.append(path + ': value outside enum')
    if isinstance(value, dict):
        required = schema.get('required', [])
        if not isinstance(required, list) or not all(isinstance(x, str) for x in required):
            limits.append(path + ': malformed required declaration')
            required = []
        for key in required:
            if key not in value:
                errors.append(path + '.' + key + ': missing required field')
        props = schema.get('properties', {})
        if not isinstance(props, dict):
            limits.append(path + ': malformed properties declaration')
            props = {}
        for key, item in value.items():
            if key in props:
                check_schema(item, props[key], path + '.' + key, errors, limits)
            elif schema.get('additionalProperties') is False:
                errors.append(path + '.' + key + ': additional property forbidden')
            elif isinstance(schema.get('additionalProperties'), dict):
                check_schema(item, schema['additionalProperties'], path + '.' + key, errors, limits)
    if isinstance(value, list) and 'items' in schema:
        for i, item in enumerate(value):
            check_schema(item, schema['items'], path + '[' + str(i) + ']', errors, limits)


def validate(case, result, root, artifact_paths=()):
    errors, limits, checked = [], [], []
    if not isinstance(case, dict) or not isinstance(result, dict):
        return {'status': 'invalid', 'errors': ['case and result must be JSON objects'], 'limitations': [], 'artifacts_checked': []}
    if 'case_id' not in case:
        limits.append('input has no case_id; identity cannot be verified')
    elif 'case_id' not in result or result.get('case_id') != case['case_id'] or type(result.get('case_id')) is not type(case['case_id']):
        errors.append('case_id: must preserve original value and type')
    contract = case.get('output_contract')
    if isinstance(contract, dict) and any(k in contract for k in ('type', 'properties', 'required')):
        check_schema(result, contract, '$', errors, limits)
    else:
        limits.append('output_contract is absent or descriptive; manually check every requested field and type')
    root = Path(root).resolve()
    # Only explicitly declared artifact paths are interpreted as files. Prose/source URLs are not paths.
    def visit(value):
        if isinstance(value, dict):
            if isinstance(value.get('path'), str):
                artifact_paths_found.append(value['path'])
            for item in value.values():
                visit(item)
        elif isinstance(value, list):
            for item in value:
                visit(item)
    artifact_paths_found = list(artifact_paths)
    visit(result.get('artifacts', []))
    for raw in dict.fromkeys(artifact_paths_found):
        p = Path(raw)
        p = p if p.is_absolute() else root / p
        resolved = p.resolve()
        if resolved != root and root not in resolved.parents:
            errors.append('artifact escapes output directory: ' + raw)
        elif not resolved.is_file() or resolved.stat().st_size == 0:
            errors.append('artifact missing, empty or not a file: ' + raw)
        else:
            checked.append(raw)
    if not checked:
        limits.append('no nonempty artifact file verified; pass --artifact for contract-specific paths')
    return {'status': 'invalid' if errors else 'needs_manual_review' if limits else 'checked',
            'errors': errors, 'limitations': sorted(set(limits)), 'artifacts_checked': checked,
            'semantic_review': 'not_performed', 'visual_review': 'not_performed'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--case', required=True)
    p.add_argument('--result', required=True)
    p.add_argument('--output-root', required=True)
    p.add_argument('--artifact', action='append', default=[])
    p.add_argument('--report', required=True)
    a = p.parse_args()
    try:
        report = validate(json.loads(Path(a.case).read_text()), json.loads(Path(a.result).read_text()), a.output_root, a.artifact)
    except (OSError, ValueError, TypeError) as e:
        report = {'status': 'invalid', 'errors': [str(e)], 'limitations': []}
    Path(a.report).parent.mkdir(parents=True, exist_ok=True)
    Path(a.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False))
    return 1 if report['status'] == 'invalid' else 2 if report['status'] == 'needs_manual_review' else 0


if __name__ == '__main__':
    raise SystemExit(main())
