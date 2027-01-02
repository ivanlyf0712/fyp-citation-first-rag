"""Vocabulary and stop words shared by tools and verification."""

from __future__ import annotations

PRIMARY_HINTS = ("consolidated statement", "statement of financial position",
                 "key accounting data", "analysis of financial statements",
                 "summary of accounting", "statement of profit or loss")
NOTES_HINT = "notes to"
SEGMENT_HINTS = ("segment", "related part", "by geography", "by business", "subsidiar")

FINANCE_SYNONYMS = {
    "loan": "gross loans and advances to customers",
    "deposit": "gross deposits from customers",
    "impairment": "impairment losses on assets",
    "charge": "impairment losses on assets",
    # question phrasing -> the line item a filing actually uses
    "cost to run": "operating expenses",
    "core lending": "net interest income",
    "non-lending": "net non-interest income",
    "fee and other": "net non-interest income",
    "set aside for loans": "impairment losses on assets",
    "tax charge": "income tax expense",
    "profit before the tax": "profit before taxation",
    "profit before any tax": "profit before taxation",
    "bottom line": "net profit",
    "what did the bank actually make": "net profit",
    "lending after paying for funding": "net interest income",
    "income before costs": "operating income",
    "fee income before costs": "fee and commission income",
    "interest spread on loans": "net interest spread",
    "workforce cost": "employee benefit expenses",
    "lend out after provisions": "loans and advances to customers",
    "keep with the bank": "gross deposits from customers",
    "share of total assets was loans": "loans and advances to customers",
    "individual customers": "personal loans",
    "lent to individual": "personal loans",
    "financial investment portfolio": "financial investments",
    "on deposit with other banks": "deposits with banks and other financial institutions",
    "profit and other gains": "total comprehensive income",
}



STOPWORDS = {"what", "was", "were", "the", "of", "for", "in", "on", "at", "that",
             "this", "how", "much", "did", "does", "do", "a", "an", "and", "or",
             "to", "from", "by", "with", "its", "their", "year", "group", "bank"}


