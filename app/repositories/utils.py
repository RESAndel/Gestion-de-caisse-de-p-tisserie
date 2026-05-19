def apply_search(query, column, search):
    if search:
        return query.filter(column.ilike(f"%{search.strip()}%"))
    return query
