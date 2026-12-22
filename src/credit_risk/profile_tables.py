"""Profile the grain, keys, links, coverage and time columns of the raw tables.

    uv run python -m credit_risk.profile_tables

Only keys and time columns are loaded. pandas does every check; the code here just
applies the same checks to each table and collects them into small result tables.
"""

import argparse

import pandas as pd

from credit_risk.config import RAW_DATA_DIR
from credit_risk.runs import save_run

RUN_NAME = "table_profile"
SENTINEL = 365243  # placeholder used by the source instead of a real day count

# Expected grain: the columns that should identify one row.
KEYS = {
    "application_train": ["SK_ID_CURR"],
    "application_test": ["SK_ID_CURR"],
    "bureau": ["SK_ID_BUREAU"],
    "bureau_balance": ["SK_ID_BUREAU", "MONTHS_BALANCE"],
    "previous_application": ["SK_ID_PREV"],
    "POS_CASH_balance": ["SK_ID_PREV", "MONTHS_BALANCE"],
    "credit_card_balance": ["SK_ID_PREV", "MONTHS_BALANCE"],
    "installments_payments": [
        "SK_ID_PREV",
        "NUM_INSTALMENT_VERSION",
        "NUM_INSTALMENT_NUMBER",
    ],
}
IDS = {
    "application_train": ["SK_ID_CURR", "TARGET"],
    "application_test": ["SK_ID_CURR"],
    "bureau": ["SK_ID_CURR", "SK_ID_BUREAU"],
    "bureau_balance": ["SK_ID_BUREAU"],
    "previous_application": ["SK_ID_CURR", "SK_ID_PREV"],
    "POS_CASH_balance": ["SK_ID_CURR", "SK_ID_PREV"],
    "credit_card_balance": ["SK_ID_CURR", "SK_ID_PREV"],
    "installments_payments": ["SK_ID_CURR", "SK_ID_PREV"],
}
APPLICATION_TIME = [
    "DAYS_BIRTH",
    "DAYS_EMPLOYED",
    "DAYS_REGISTRATION",
    "DAYS_ID_PUBLISH",
    "DAYS_LAST_PHONE_CHANGE",
]
# "event": something already observed. "schedule": a planned date, may be future.
TIME = {
    "application_train": dict.fromkeys(APPLICATION_TIME, "event"),
    "application_test": dict.fromkeys(APPLICATION_TIME, "event"),
    "bureau": {
        "DAYS_CREDIT": "event",
        "DAYS_CREDIT_UPDATE": "event",
        "DAYS_ENDDATE_FACT": "event",
        "DAYS_CREDIT_ENDDATE": "schedule",
    },
    "bureau_balance": {"MONTHS_BALANCE": "event"},
    "previous_application": {
        "DAYS_DECISION": "event",
        "DAYS_FIRST_DRAWING": "event",
        "DAYS_FIRST_DUE": "schedule",
        "DAYS_LAST_DUE_1ST_VERSION": "schedule",
        "DAYS_LAST_DUE": "schedule",
        "DAYS_TERMINATION": "schedule",
    },
    "POS_CASH_balance": {"MONTHS_BALANCE": "event"},
    "credit_card_balance": {"MONTHS_BALANCE": "event"},
    "installments_payments": {
        "DAYS_ENTRY_PAYMENT": "event",
        "DAYS_INSTALMENT": "schedule",
    },
}
HISTORY = [name for name in KEYS if not name.startswith("application")]
PARAMS = {"keys": KEYS, "time": TIME, "sentinel": SENTINEL}


def raw_path(name):
    return RAW_DATA_DIR / f"{name}.csv"


def inputs():
    return [raw_path(name) for name in KEYS] + [__file__]


def read(name):
    columns = list(dict.fromkeys(IDS[name] + KEYS[name] + list(TIME[name])))
    return pd.read_csv(raw_path(name), usecols=columns)


def grain_row(name, data):
    key = KEYS[name]
    repeated = data.duplicated(key, keep=False)
    return {
        "table": name,
        "rows": len(data),
        "columns": len(pd.read_csv(raw_path(name), nrows=0).columns),
        "expected_key": " + ".join(key),
        "rows_missing_key": int(data[key].isna().any(axis=1).sum()),
        "rows_sharing_key": int(repeated.sum()),
        "applications": data["SK_ID_CURR"].nunique() if "SK_ID_CURR" in data else pd.NA,
    }


def link_row(child, data, column, parent, parent_ids):
    orphan = ~data[column].isin(parent_ids)
    return {
        "child": child,
        "parent": parent,
        "key": column,
        "child_ids": data[column].nunique(),
        "orphan_ids": data.loc[orphan, column].nunique(),
        "child_rows": len(data),
        "orphan_rows": int(orphan.sum()),
    }


def time_rows(name, data):
    for column, kind in TIME[name].items():
        values = data[column].dropna()
        real = values[values != SENTINEL]
        yield {
            "table": name,
            "column": column,
            "kind": kind,
            "rows": len(data),
            "missing": len(data) - len(values),
            "sentinel": len(values) - len(real),
            "min": real.min(),
            "max": real.max(),
            "after_application": int((real > 0).sum()),
            "at_application": int((real == 0).sum()),
        }


def installment_detail():
    """Explain why several payment rows can share one instalment."""
    data = pd.read_csv(raw_path("installments_payments"))
    key = KEYS["installments_payments"]
    exact = int(data.duplicated().sum())
    shared = data[data.duplicated(key, keep=False)]
    per_key = shared.groupby(key).agg(
        payments=("SK_ID_CURR", "size"),
        due_days=("DAYS_INSTALMENT", "nunique"),
        due_amounts=("AMT_INSTALMENT", "nunique"),
        paid_days=("DAYS_ENTRY_PAYMENT", "nunique"),
    )
    same_due = (per_key.due_days == 1) & (per_key.due_amounts == 1)
    paid = shared.groupby(key).agg(
        paid=("AMT_PAYMENT", "sum"), due=("AMT_INSTALMENT", "first")
    )
    gap = (paid.paid - paid.due).round(2)
    checks = {
        "Instalments with more than one row": len(per_key),
        "... same due day and due amount": int(same_due.sum()),
        "... paid on different days": int((per_key.paid_days > 1).sum()),
        "... payments add up to the due amount": int((gap == 0).sum()),
        "... payments add up to less": int((gap < 0).sum()),
        "... payments add up to more": int((gap > 0).sum()),
        "Rows that are exact duplicates": exact,
    }
    sizes = data.groupby(key).size().clip(upper=5).value_counts().sort_index()
    return (
        pd.DataFrame({"check": checks.keys(), "count": checks.values()}),
        pd.DataFrame({"rows_per_instalment": sizes.index, "instalments": sizes.values}),
    )


def hidden_future():
    """Previous loans whose last due date is the placeholder, by original schedule."""
    data = pd.read_csv(
        raw_path("previous_application"),
        usecols=["DAYS_LAST_DUE", "DAYS_LAST_DUE_1ST_VERSION"],
    )
    original = data.loc[data.DAYS_LAST_DUE == SENTINEL, "DAYS_LAST_DUE_1ST_VERSION"]
    groups = {
        "Original last due date after the application": (original > 0)
        & (original != SENTINEL),
        "Original last due date on or before the application": original <= 0,
        "Original last due date also 365243": original == SENTINEL,
        "Original last due date missing": original.isna(),
    }
    return pd.DataFrame(
        {"group": groups.keys(), "loans": [int(g.sum()) for g in groups.values()]}
    )


def profile():
    train = read("application_train")
    test = read("application_test")
    splits = {"train": train.SK_ID_CURR, "test": test.SK_ID_CURR}
    every_client = pd.concat(splits.values())

    grain, links, times, coverage, per_client, consistency = [], [], [], [], [], []
    for name, data in (("application_train", train), ("application_test", test)):
        grain.append(grain_row(name, data))
        times.extend(time_rows(name, data))

    parents = {}
    for name in HISTORY:  # parents come before their children in KEYS
        data = read(name)
        grain.append(grain_row(name, data))
        times.extend(time_rows(name, data))

        if name == "bureau":
            parents["bureau"] = data[["SK_ID_BUREAU", "SK_ID_CURR"]]
        if name == "previous_application":
            parents["previous"] = data[["SK_ID_PREV", "SK_ID_CURR"]]

        if name == "bureau_balance":
            bureau = parents["bureau"]
            links.append(
                link_row(name, data, "SK_ID_BUREAU", "bureau", bureau.SK_ID_BUREAU)
            )
            # bureau_balance has no client id: it is reached through bureau.
            data = data[["SK_ID_BUREAU"]].merge(bureau, on="SK_ID_BUREAU")
        else:
            links.append(
                link_row(name, data, "SK_ID_CURR", "application", every_client)
            )

        if name in ("POS_CASH_balance", "credit_card_balance", "installments_payments"):
            previous = parents["previous"]
            links.append(
                link_row(
                    name,
                    data,
                    "SK_ID_PREV",
                    "previous_application",
                    previous.SK_ID_PREV,
                )
            )
            pairs = data[["SK_ID_PREV", "SK_ID_CURR"]].drop_duplicates()
            matched = pairs.merge(previous, on="SK_ID_PREV", suffixes=("", "_parent"))
            consistency.append(
                {
                    "table": name,
                    "matched_loans": matched.SK_ID_PREV.nunique(),
                    "id_mismatch": int(
                        (matched.SK_ID_CURR != matched.SK_ID_CURR_parent).sum()
                    ),
                }
            )

        counts = data.SK_ID_CURR.value_counts()
        for split, ids in splits.items():
            found = counts[counts.index.isin(ids)]
            coverage.append(
                {
                    "table": name,
                    "split": split,
                    "applications": len(ids),
                    "with_history": len(found),
                }
            )
        linked = counts[counts.index.isin(every_client)]
        quantiles = linked.quantile([0.25, 0.5, 0.75, 0.95])
        per_client.append(
            {
                "table": name,
                "applications_with_rows": len(linked),
                "p25": quantiles[0.25],
                "median": quantiles[0.5],
                "p75": quantiles[0.75],
                "p95": quantiles[0.95],
                "max": linked.max(),
            }
        )

    detail, sizes = installment_detail()
    target = train.TARGET.value_counts().rename_axis("target").reset_index()
    return {
        "grain": pd.DataFrame(grain),
        "links": pd.DataFrame(links),
        "consistency": pd.DataFrame(consistency),
        "coverage": pd.DataFrame(coverage),
        "per_client": pd.DataFrame(per_client),
        "time": pd.DataFrame(times),
        "instalment_checks": detail,
        "instalment_sizes": sizes,
        "target": target,
        "hidden_future": hidden_future(),
        "id_overlap": pd.DataFrame(
            {"ids_in_train_and_test": [int(train.SK_ID_CURR.isin(test.SK_ID_CURR).sum())]}
        ),
    }


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    save_run(RUN_NAME, profile(), PARAMS, inputs())
    print("saved", RUN_NAME)
