"""Drop-in patch: improve local rebuild by GLOBAL merging of stable facets that became connected.

Why: Without this, two facets of the same color that become connected through the rebuilt ROI remain separate IDs,
causing internal borders to be drawn (looks like noisy edge-detection). The original code mentions this case and
rebuilds/merges accordingly. citeturn12search19

How to apply:
- Import merge_facet_into from backend/pbn/facet_merge.py
- After union-find is built (uf), call merge_facet_into for each non-representative id.

This file is documentation only. See PATCH3_README.txt.
"""
