"""Checker functions: one per catalog rule, named after its id with "-" read
as "_" (rule no-orphans is no_orphans).

Each takes the resolved document and yields (pointer, message) for every
problem it finds, where pointer is a JSON pointer into the document. A name
starting with "_" is a helper, such as a rule other rules derive from; every
other function here must be a catalog rule.
"""
