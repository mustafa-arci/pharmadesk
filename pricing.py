PRICE_LABELS = {
    "sale_1": "Sale price 1",
    "sale_2": "Sale price 2",
    "sale_3": "Sale price 3",
    "fifo": "FIFO cost",
    "average": "Weighted average cost",
    "purchase": "Last purchase cost",
}
DEFAULT_PRICE = "sale_1"
COST_BASES = {"fifo", "average", "purchase"}


def allowed_bases(role, group):
    if group:
        return group["sale_price_bases"]
    if role == "admin":
        return list(PRICE_LABELS)
    return [DEFAULT_PRICE] if role == "sales" else []


def stock_costs(db, today, bases):
    costs = {}

    if {"fifo", "average"}.intersection(bases):
        rows = db.execute("""
            WITH reserved AS (
                SELECT a.batch_id,SUM(a.quantity) held FROM order_batches a
                JOIN orders o ON o.id=a.order_id WHERE o.status IN ('picking','ready') GROUP BY a.batch_id
            ), available AS (
                SELECT b.id,b.product_id,b.cost,b.quantity-COALESCE(r.held,0) units
                FROM batches b LEFT JOIN reserved r ON r.batch_id=b.id
                WHERE b.expiry>=? AND b.quantity>COALESCE(r.held,0)
            ), priced AS (
                SELECT product_id,FIRST_VALUE(cost) OVER (PARTITION BY product_id ORDER BY id) fifo,
                    ROUND(SUM(cost::numeric*units) OVER (PARTITION BY product_id)
                          /SUM(units) OVER (PARTITION BY product_id))::bigint average
                FROM available
            ) SELECT DISTINCT product_id,fifo,average FROM priced
        """, (today,))
        for row in rows:
            costs[row["product_id"]] = {"fifo": row["fifo"], "average": row["average"]}

    if "purchase" in bases:
        rows = db.execute("""
            SELECT DISTINCT ON (b.product_id) b.product_id,l.cost FROM purchase_lines l
            JOIN purchases p ON p.id=l.purchase_id JOIN batches b ON b.id=l.batch_id
            ORDER BY b.product_id,p.created DESC,p.id DESC,l.id DESC
        """)
        for row in rows:
            costs.setdefault(row["product_id"], {})["purchase"] = row["cost"]
    return costs


def product_prices(product, bases, costs):
    available = {"sale_1": product["price"], "sale_2": product["price_2"], "sale_3": product["price_3"],
                 **costs.get(product["id"], {})}
    return {basis: available[basis] for basis in bases if available.get(basis) is not None}
