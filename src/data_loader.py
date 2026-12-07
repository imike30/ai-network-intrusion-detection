"""Read the official preprocessed partitions and define the model inputs."""

from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SOURCE = "https://research.unsw.edu.au/projects/unsw-nb15-dataset"
SEED = 42
TRAIN = "UNSW_NB15_training-set.csv"
TEST = "UNSW_NB15_testing-set.csv"
CATEGORICAL = ("proto", "service", "state")
EXCLUDED = ("id", "attack_cat", "label")
NUMERIC = tuple("""
    dur spkts dpkts sbytes dbytes rate sttl dttl sload dload sloss dloss
    sinpkt dinpkt sjit djit swin stcpb dtcpb dwin tcprtt synack ackdat smean
    dmean trans_depth response_body_len ct_srv_src ct_state_ttl ct_dst_ltm
    ct_src_dport_ltm ct_dst_sport_ltm ct_dst_src_ltm is_ftp_login ct_ftp_cmd
    ct_flw_http_mthd ct_src_ltm ct_srv_dst is_sm_ips_ports
""".split())
FEATURES = NUMERIC + CATEGORICAL


def read_partition(filename, columns, data_dir=DATA):
    path = Path(data_dir) / filename
    if not path.is_file():
        raise FileNotFoundError(
            f"Missing {path}. Download the official preprocessed CSV from {SOURCE} "
            "and place it in the project's data folder. See README.md."
        )
    headers = set(pd.read_csv(path, nrows=0, encoding="utf-8-sig").columns)
    if headers != set(FEATURES + EXCLUDED):
        raise ValueError(f"{path.name} has an unexpected schema. Use the official preprocessed CSV.")
    return pd.read_csv(path, usecols=list(columns), encoding="utf-8-sig")


def training_data(data_dir=DATA):
    return read_partition(TRAIN, FEATURES + EXCLUDED, data_dir)


def model_inputs(frame):
    features = frame.loc[:, list(FEATURES)].copy()
    features[list(NUMERIC)] = features[list(NUMERIC)].apply(pd.to_numeric)
    return features


def binary_labels(frame):
    labels = frame["label"]
    if not labels.isin([0, 1]).all():
        raise ValueError("The label column must contain only 0 and 1.")
    return labels.astype(int)


def development_split(frame):
    labels = binary_labels(frame)
    return train_test_split(
        model_inputs(frame), labels, test_size=0.2, stratify=labels, random_state=SEED
    )


def test_inputs(data_dir=DATA):
    frame = read_partition(TEST, ("id",) + FEATURES, data_dir)
    return frame["id"], model_inputs(frame)


def test_truth(data_dir=DATA):
    frame = read_partition(TEST, ("id", "label"), data_dir)
    return frame.assign(label=binary_labels(frame))
