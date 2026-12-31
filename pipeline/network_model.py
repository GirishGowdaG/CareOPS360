"""Direct multi-horizon forecasts from a trailing year of synthetic daily counts."""

from pipeline.network import DAY, SITES, demand, verify_scores


def predict(day, metrics, history, model, estimator):
    x, y, future, scores = [], [], [], []
    for site in SITES:
        dates = [day - i * DAY for i in reversed(range(365))]
        counts = [history.get((site, d), demand(site, d)) for d in dates]
        counts[-1] = metrics[site]["admissions"]
        for i in range(27, 365):
            for h in range(1, 8):
                target = dates[i] + h * DAY
                baseline = counts[i + h - 7]
                features = [
                    int(site[1:]),
                    h,
                    target.weekday(),
                    counts[i],
                    counts[i - 1],
                    counts[i - 7],
                    sum(counts[i - 6 : i + 1]) / 7,
                    sum(counts[i - 27 : i + 1]) / 28,
                    baseline,
                ]
                if i + h < len(counts):
                    x.append(features)
                    y.append(counts[i + h])
                elif i == 364:
                    future.append(features)
                    scores.append(
                        {
                            "site": site,
                            "cutoff": str(day),
                            "day": str(target),
                            "horizon": h,
                            "baseline": baseline,
                            "model": model,
                        }
                    )
    estimator.fit(x, y)
    for score, value in zip(scores, estimator.predict(future), strict=True):
        score["forecast"] = round(float(value), 2)
    verify_scores(scores, day)
    return scores
