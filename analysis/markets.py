"""Here we have the revenue weights per establishment that are used to compute market shares."""
from statistics import median


def establishment_weights(establishments, revenue, year):
    """Split each company's revenue across its establishments by number of employees. We use rows from estalbishments.csv for establishments.
   {(year, orgnr): revenue} from accounts.csv for revenue, companies without accounts get employees x median revenue per employee and
    returns is {est_id: weight}."""
    year = str(year)
    rows = [e for e in establishments if e["year"] == year]

    employees = {} # Here we have total employees per company for this year
    for e in rows:
        employees[e["orgnr"]] = employees.get(e["orgnr"], 0) + int(e["employees"])

    per_employee = [revenue[(year, orgnr)] / n for orgnr, n in employees.items()  # Here we use median revenue per employee, for companies without accounts.
                    if (year, orgnr) in revenue and n > 0]
    fallback = median(per_employee) if per_employee else 0.0

    weights = {}
    for e in rows:
        orgnr, n = e["orgnr"], int(e["employees"])
        if (year, orgnr) in revenue and employees[orgnr] > 0:
            weights[e["est_id"]] = revenue[(year, orgnr)] * n / employees[orgnr]
        else:
            weights[e["est_id"]] = n * fallback
    return weights