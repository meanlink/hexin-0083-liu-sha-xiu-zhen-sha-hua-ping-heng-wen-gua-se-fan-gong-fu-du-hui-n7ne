from hashlib import sha256
import json

import numpy as np
from sklearn.linear_model import TheilSenRegressor


def vector(row):
    return [row["strength"]/10,row["repeats"],row["span_mm"]/10,float(row["packing"]=="compact")]


def estimate(data,scenario):
    if len(data)<40 or len({row["packing"] for row in data})<2:
        raise ValueError("Need two packing grades and enough stripe samples")
    train=[row for index,row in enumerate(data) if index%5]
    hold=[row for index,row in enumerate(data) if not index%5]
    model=TheilSenRegressor(max_subpopulation=2400,random_state=83,tol=1e-4).fit(
        [vector(row) for row in train],[row["reveal_mm"] for row in train],
    )
    err=np.abs(model.predict([vector(row) for row in hold])-[row["reveal_mm"] for row in hold])
    return {"predicted_mm":round(max(0,float(model.predict([vector(scenario)])[0])),5),
            "median_absolute_error":round(float(np.median(err)),5),
            "heldout":len(hold),"fit_count":len(train),"breakdown_point":round(float(model.breakdown_),6),
            "digest":sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()}
