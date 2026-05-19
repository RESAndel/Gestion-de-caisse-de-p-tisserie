from decimal import Decimal, ROUND_HALF_UP


CENT = Decimal("0.01")


def money(value):
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def calculate_line_total(unit_price, quantity):
    if int(quantity) <= 0:
        raise ValueError("La quantite doit etre positive.")
    return money(unit_price) * int(quantity)


def calculate_sale_total(lines):
    return money(sum(calculate_line_total(line["prix"], line["quantite"]) for line in lines))


def calculate_change(total, payments):
    total = money(total)
    received = sum(money(payment["montant_recu"]) for payment in payments)
    if received < total:
        raise ValueError("Le montant recu est insuffisant.")
    return money(received - total)
