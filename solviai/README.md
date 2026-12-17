# Solvi AI

A deviation assistant and an AI portfolio for Solvi, the fictional solar and battery installer.
It reuses Solvi's platform and generated data.

All data is made up. No real customers, companies or people. The procedures are written for Solvi
and are not real installation guidance.

## Parts

The deviation assistant:

1. About 500 generated deviations and a set of Solvi procedures. Personal data is removed first.
2. Extraction: event, root cause and action as JSON, joined with installation and customer data.
3. Search over the procedures and earlier deviations, suggesting actions with their sources.
4. An agent that answers questions by querying the platform.
5. A fixed test set, checked on every push.
6. Cost per case, and batch runs compared with one case at a time.

The portfolio: AI use cases for Solvi, a business case for the assistant, governance and a roadmap.

## How to run

```
python generator/generate.py                Solvi's data
python solviai/makedata.py                  500 deviations and their answer key in solviai/data/
python solviai/evals/scoreanonymise.py      scores the anonymisation step against the answer key
```

`deviations.csv` holds the deviations as a field worker writes them. `truth.csv` holds what each text
really says: event, root cause, action, procedure section and any planted personal data. It is the answer
key for scoring, and no model sees it. The procedures are in `solviai/procedures/`.

## Keys

Azure keys live in `solviai/.env` on your own machine. Git ignores `.env` files, and no key goes in the repo.
Generated data goes to `solviai/data/`, which git also ignores.
