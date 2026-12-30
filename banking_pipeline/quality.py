def validate_banks(banks):

    certificates = [
        bank["data"]["CERT"]
        for bank in banks
    ]

    total = len(certificates)
    unique = len(set(certificates))

    return {
        "total": total,
        "unique": unique,
        "duplicates": total - unique
    }