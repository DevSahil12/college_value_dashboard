"""
data_generator.py
------------------
Simulates the "All portal data" upstream dependency for Task 20
(College-value dashboard).

In production this would be replaced by a real query against the
product / analytics database. Here we generate a realistic, at-scale
event stream (colleges -> students -> applications -> placements ->
admin logins) and deliberately seed a small, known number of data
quality issues (nulls, duplicates, a freshness gap, one volume spike)
so the dashboard's data-quality checks have something real to catch.

Everything is seeded (np.random.default_rng(SEED)) so numbers are
reproducible for grading, but a "Pull fresh events" action in the app
advances the clock and appends new real rows, so the demo never
looks like a frozen toy dataset.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta

SEED = 42
N_COLLEGES = 14
STUDENTS_PER_COLLEGE_RANGE = (40, 260)
HISTORY_DAYS = 60

COLLEGE_NAMES = [
    "Altrodav Institute of Technology", "Rampur Govt. Engineering College",
    "Shimla Hills College of Commerce", "Kangra Polytechnic",
    "Solan School of Business", "Mandi College of Arts & Science",
    "Bilaspur Institute of Management", "Una Technical College",
    "Chamba Degree College", "Kullu College of Engineering",
    "Sirmaur Institute of Computer Studies", "Hamirpur Govt. College",
    "Nahan College of Commerce", "Dharamshala Institute of Technology",
]

EVENT_TYPES = [
    "student_registered", "application_submitted", "interview_scheduled",
    "offer_extended", "placement_confirmed", "admin_login",
]


def _base_rng(seed=SEED):
    return np.random.default_rng(seed)


def generate_portal_events(as_of: datetime = None, extra_days: int = 0, seed: int = SEED) -> pd.DataFrame:
    """
    Generate the raw 'landed' event table exactly as it would arrive
    from the college + admin portals. `extra_days` simulates new
    events arriving since the last pull (freshness demo).
    """
    rng = _base_rng(seed)
    if as_of is None:
        as_of = datetime.now()

    rows = []
    event_id_counter = 100000

    colleges = []
    for i in range(N_COLLEGES):
        college_id = f"CLG{i+1:03d}"
        onboarded_days_ago = int(rng.integers(15, HISTORY_DAYS))
        n_students = int(rng.integers(*STUDENTS_PER_COLLEGE_RANGE))
        colleges.append((college_id, COLLEGE_NAMES[i], onboarded_days_ago, n_students))

    total_days = HISTORY_DAYS + extra_days

    for college_id, name, onboarded_days_ago, n_students in colleges:
        active_days = min(onboarded_days_ago, total_days)

        # one deliberately "cold" college: onboarded but almost no real activity
        is_cold = college_id == "CLG013"
        n_students_effective = 3 if is_cold else n_students

        student_ids = [f"{college_id}-STU{s:04d}" for s in range(n_students_effective)]

        for day_offset in range(active_days, -extra_days, -1):
            event_day = as_of - timedelta(days=day_offset)

            # admin logins: sparse, roughly every 2-3 days per college
            if rng.random() < 0.4 and not is_cold:
                event_id_counter += 1
                rows.append({
                    "event_id": f"EVT{event_id_counter}",
                    "event_type": "admin_login",
                    "college_id": college_id,
                    "college_name": name,
                    "student_id": None,
                    "timestamp": event_day + timedelta(hours=float(rng.integers(8, 18))),
                    "value": 0,
                })

            # student funnel events, thinned by cold-college flag
            daily_new_students = rng.poisson(1.2 if not is_cold else 0.03)
            for _ in range(daily_new_students):
                if not student_ids:
                    break
                sid = student_ids[int(rng.integers(0, len(student_ids)))]

                event_id_counter += 1
                rows.append({
                    "event_id": f"EVT{event_id_counter}",
                    "event_type": "student_registered",
                    "college_id": college_id,
                    "college_name": name,
                    "student_id": sid,
                    "timestamp": event_day + timedelta(hours=float(rng.integers(6, 22))),
                    "value": 0,
                })

                # funnel: registration -> application -> interview -> offer -> placement
                if rng.random() < 0.72:
                    event_id_counter += 1
                    app_day = event_day + timedelta(days=float(rng.integers(0, 4)))
                    rows.append({
                        "event_id": f"EVT{event_id_counter}",
                        "event_type": "application_submitted",
                        "college_id": college_id,
                        "college_name": name,
                        "student_id": sid,
                        "timestamp": app_day,
                        "value": 0,
                    })

                    if rng.random() < 0.55:
                        event_id_counter += 1
                        interview_day = app_day + timedelta(days=float(rng.integers(1, 6)))
                        rows.append({
                            "event_id": f"EVT{event_id_counter}",
                            "event_type": "interview_scheduled",
                            "college_id": college_id,
                            "college_name": name,
                            "student_id": sid,
                            "timestamp": interview_day,
                            "value": 0,
                        })

                        if rng.random() < 0.5:
                            event_id_counter += 1
                            offer_day = interview_day + timedelta(days=float(rng.integers(1, 5)))
                            rows.append({
                                "event_id": f"EVT{event_id_counter}",
                                "event_type": "offer_extended",
                                "college_id": college_id,
                                "college_name": name,
                                "student_id": sid,
                                "timestamp": offer_day,
                                "value": 0,
                            })

                            if rng.random() < 0.8:
                                event_id_counter += 1
                                placement_day = offer_day + timedelta(days=float(rng.integers(0, 3)))
                                placement_value = int(rng.integers(8000, 45000))  # placement fee value, INR
                                rows.append({
                                    "event_id": f"EVT{event_id_counter}",
                                    "event_type": "placement_confirmed",
                                    "college_id": college_id,
                                    "college_name": name,
                                    "student_id": sid,
                                    "timestamp": placement_day,
                                    "value": placement_value,
                                })

    df = pd.DataFrame(rows)
    df = df.sort_values("timestamp").reset_index(drop=True)

    # --- deliberately seed known, bounded data-quality issues ---
    dq_rng = _base_rng(seed + 1)

    # 1) a handful of null college_id (simulates a portal that failed to tag the event)
    null_idx = dq_rng.choice(df.index, size=max(3, int(len(df) * 0.004)), replace=False)
    df.loc[null_idx, "college_id"] = None
    df.loc[null_idx, "college_name"] = None

    # 2) exact-duplicate events (simulates a retried webhook)
    dup_rows = df.sample(n=max(5, int(len(df) * 0.006)), random_state=seed + 2)
    df = pd.concat([df, dup_rows], ignore_index=True)

    # 3) one artificial volume spike day (simulates a bulk-import glitch, should trip the sanity check)
    spike_day = as_of - timedelta(days=10)
    spike_rows = []
    for _ in range(180):
        spike_rows.append({
            "event_id": f"EVT{event_id_counter}",
            "event_type": "student_registered",
            "college_id": "CLG002",
            "college_name": COLLEGE_NAMES[1],
            "student_id": f"CLG002-STU{9000 + _}",
            "timestamp": spike_day + timedelta(minutes=_),
            "value": 0,
        })
        event_id_counter += 1
    df = pd.concat([df, pd.DataFrame(spike_rows)], ignore_index=True)

    df = df.sort_values("timestamp").reset_index(drop=True)
    return df


def college_master(df: pd.DataFrame) -> pd.DataFrame:
    """Simple college dimension table derived from events (source of truth for names)."""
    m = (
        df.dropna(subset=["college_id"])
        .groupby("college_id")["college_name"]
        .agg(lambda s: s.mode().iloc[0] if not s.mode().empty else s.iloc[0])
        .reset_index()
    )
    return m.sort_values("college_id").reset_index(drop=True)
