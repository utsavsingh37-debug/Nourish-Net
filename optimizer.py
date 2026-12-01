import math
import pandas as pd
import pulp


def distance_km(lat1, lon1, lat2, lon2):

    radius = 6371

    lat1 = math.radians(float(lat1))
    lat2 = math.radians(float(lat2))

    dlat = lat2 - lat1
    dlon = math.radians(
        float(lon2) - float(lon1)
    )

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return radius * 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a)
    )


def compatible(food_type, accepted_types):

    accepted = str(accepted_types).strip().lower()

    if accepted in ("all", "any", ""):
        return True

    choices = [
        x.strip().lower()
        for x in accepted.split(",")
    ]

    return food_type.strip().lower() in choices


def optimize_food(donors, ngos):

    columns = [
        "Donor_ID",
        "Donor_Name",
        "NGO_ID",
        "NGO_Name",
        "Food_Type",
        "Amount_kg",
        "Distance_km"
    ]

    if donors.empty or ngos.empty:
        return pd.DataFrame(columns=columns)

    donors = donors.reset_index(drop=True)
    ngos = ngos.reset_index(drop=True)

    model = pulp.LpProblem(
        "NourishNet_Food_Allocation",
        pulp.LpMaximize
    )

    donor_ids = donors["id"].tolist()
    ngo_ids = ngos["id"].tolist()

    variables = {}

    distances = {}

    scores = {}

    for _, donor in donors.iterrows():

        for _, ngo in ngos.iterrows():

            d = int(donor["id"])
            n = int(ngo["id"])

            dist = distance_km(
                donor["latitude"],
                donor["longitude"],
                ngo["latitude"],
                ngo["longitude"]
            )

            distances[(d, n)] = dist

            variables[(d, n)] = pulp.LpVariable(
                f"food_{d}_{n}",
                lowBound=0,
                cat="Continuous"
            )

            is_compatible = compatible(
                donor["food_type"],
                ngo["accepted_types"]
            )

            if not is_compatible:
                model += variables[(d, n)] == 0

            urgent_bonus = (
                20 if int(donor["urgent"]) == 1 else 0
            )

            expiry = max(
                1,
                float(donor["expiry_hours"])
            )

            expiry_bonus = max(
                0,
                12 - min(expiry, 12)
            )

            distance_penalty = min(dist, 150) * 0.1

            scores[(d, n)] = (
                100
                + urgent_bonus
                + expiry_bonus
                - distance_penalty
            )

    model += pulp.lpSum(
        variables[(d, n)] * scores[(d, n)]
        for d in donor_ids
        for n in ngo_ids
    )

    for _, donor in donors.iterrows():

        d = int(donor["id"])

        model += pulp.lpSum(
            variables[(d, n)]
            for n in ngo_ids
        ) <= max(
            0,
            float(donor["quantity"])
        )

    for _, ngo in ngos.iterrows():

        n = int(ngo["id"])

        model += pulp.lpSum(
            variables[(d, n)]
            for d in donor_ids
        ) <= max(
            0,
            float(ngo["capacity"])
        )

    status = model.solve(
        pulp.PULP_CBC_CMD(msg=False)
    )

    if pulp.LpStatus[status] != "Optimal":
        raise RuntimeError(
            f"Optimizer status: {pulp.LpStatus[status]}"
        )

    donor_names = donors.set_index("id")["name"].to_dict()
    ngo_names = ngos.set_index("id")["name"].to_dict()
    food_names = donors.set_index("id")["food_type"].to_dict()

    results = []

    for d in donor_ids:

        for n in ngo_ids:

            value = variables[(d, n)].value()

            if value is not None and value > 0.001:

                results.append({

                    "Donor_ID": d,
                    "Donor_Name": donor_names[d],

                    "NGO_ID": n,
                    "NGO_Name": ngo_names[n],

                    "Food_Type": food_names[d],

                    "Amount_kg": round(float(value), 2),

                    "Distance_km": round(
                        distances[(d, n)],
                        2
                    )

                })

    return pd.DataFrame(results)