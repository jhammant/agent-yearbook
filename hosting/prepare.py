"""Produce a self-contained CloudFormation template, reusing the exact browser validator."""

from pathlib import Path
from textwrap import indent

HERE = Path(__file__).resolve().parent
assets = HERE.parent / "yearbook" / "assets"
bundle = (assets / "recap.js").read_text() + "\n" + (HERE / "lambda.cjs").read_text()
template = (HERE / "stack.yml").read_text().replace("%%HANDLER%%", indent(bundle, " " * 10))
output = HERE.parent / "dist" / "stack.yml"
output.parent.mkdir(exist_ok=True)
output.write_text(template)
