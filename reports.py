from collections import defaultdict
from datetime import date, timedelta

INTERVALS = ("day", "week", "month")
RETURN_REPORTS = ("sales-returns", "purchase-returns")
REPORTS = ("sales", "purchases", "inventory", *RETURN_REPORTS)
PAGE_SIZE = 75


def date_range(filters, today):
    try:
        start = date.fromisoformat(filters.get("start") or today[:7]+"-01")
        end = date.fromisoformat(filters.get("end") or today)
    except ValueError:
        raise ValueError("Enter valid report dates.") from None
    if start > end:
        raise ValueError("The start date must be on or before the end date.")
    return start.isoformat(),end.isoformat()


def filter_id(value):
    if not value:
        return None
    if not value.isascii() or not value.isdigit() or len(value) > 9 or int(value) < 1:
        raise ValueError("Choose a valid report filter.")
    return int(value)


def bucket(stamp, interval):
    if interval == "day":
        return stamp[:10]
    if interval == "month":
        return stamp[:7]+"-01"
    day = date.fromisoformat(stamp[:10])
    return (day-timedelta(days=day.weekday())).isoformat()


def invoice_lines(db, kind, start, end, item, contact):
    if kind == "sales":
        conditions = ["o.status IN ('paid','credit')", "o.completed_at>=?", "o.completed_at<=?"]
        args = [start,end+"T~"]
        if contact == "walk-in":
            conditions.append("o.customer_id IS NULL")
        elif contact:
            conditions.append("o.customer_id=?")
            args.append(filter_id(contact))
        if item:
            conditions.append("l.product_id=?")
            args.append(item)
        sql = """SELECT o.id invoice_id,printf('SO-%04d',o.id) reference,o.completed_at occurred,
                 COALESCE(c.name,'Walk-in customer') counterparty,p.id item_id,p.name item,p.sku,
                 l.quantity,l.price unit_price,l.quantity*l.price total,i.entered_by,NULL batch
                 FROM orders o JOIN order_lines l ON l.order_id=o.id JOIN products p ON p.id=l.product_id
                 LEFT JOIN contacts c ON c.id=o.customer_id
                 LEFT JOIN invoice_origins i ON i.kind='sale' AND i.invoice_id=o.id"""
        order = "o.completed_at DESC,o.id DESC,p.name"
    else:
        conditions = ["o.created>=?", "o.created<=?"]
        args = [start,end+"T~"]
        if contact:
            conditions.append("o.supplier_id=?")
            args.append(filter_id(contact))
        if item:
            conditions.append("b.product_id=?")
            args.append(item)
        sql = """SELECT o.id invoice_id,o.invoice reference,o.created occurred,c.name counterparty,p.id item_id,p.name item,
                 p.sku,l.quantity,l.cost unit_price,l.quantity*l.cost total,i.entered_by,b.lot batch
                 FROM purchases o JOIN contacts c ON c.id=o.supplier_id JOIN purchase_lines l ON l.purchase_id=o.id
                 JOIN batches b ON b.id=l.batch_id JOIN products p ON p.id=b.product_id
                 LEFT JOIN invoice_origins i ON i.kind='purchase' AND i.invoice_id=o.id"""
        order = "o.created DESC,o.id DESC,p.name,b.lot"
    return db.execute(sql+" WHERE "+" AND ".join(conditions)+" ORDER BY "+order,args)


def transactions_report(db, kind, start, end, interval, item, contact, offset, page_size):
    grouped = {}
    invoices = set()
    quantity = amount = length = 0
    details = []
    for row in invoice_lines(db,kind,start,end,item,contact):
        period = bucket(row["occurred"],interval)
        group = grouped.setdefault(period,{"period":period,"quantity":0,"total":0,"invoices":set()})
        group["quantity"] += row["quantity"]
        group["total"] += row["total"]
        group["invoices"].add(row["invoice_id"])
        quantity += row["quantity"]
        amount += row["total"]
        invoices.add(row["invoice_id"])
        if page_size is None or offset <= length < offset+page_size:
            details.append(dict(row))
        length += 1
    for group in grouped.values():
        group["invoices"] = len(group["invoices"])
    return {"totals":{"quantity":quantity,"total":amount,"invoices":len(invoices)},
            "periods":[grouped[key] for key in sorted(grouped,reverse=True)],
            "details":details,"detail_count":length,"offset":offset,"page_size":page_size}


def return_events(db, kind, start, end, item, contact):
    sale = kind == "sales-returns"
    table = "orders" if sale else "purchases"
    link = "order_id" if sale else "purchase_id"
    party = "customer_id" if sale else "supplier_id"
    invoice_ref = "printf('SO-%04d',o.id)" if sale else "o.invoice"
    return_ref = "printf('SR-%04d',e.id)" if sale else "printf('PR-%04d',e.id)"
    origin = "sale" if sale else "purchase"
    invoice_join = f"""JOIN {table} o ON o.id=e.{link}
                      LEFT JOIN contacts c ON c.id=o.{party}
                      LEFT JOIN invoice_origins i ON i.kind='{origin}' AND i.invoice_id=o.id"""
    conditions = ["e.created BETWEEN ? AND ?"]
    params = [start,end+"T~"]
    if sale and contact == "walk-in":
        conditions.append(f"o.{party} IS NULL")
    elif contact:
        conditions.append(f"o.{party}=?")
        params.append(filter_id(contact))
    where = " AND ".join(conditions)
    return_item = " AND l.product_id=?" if item is not None else ""
    refund_item = f""" AND EXISTS (SELECT 1 FROM invoice_returns r JOIN invoice_return_lines l ON l.return_id=r.id
                                  WHERE r.{link}=e.{link} AND r.created<=e.created AND l.product_id=?)""" if item is not None else ""
    args = [*params,item] if item is not None else params
    return db.execute(f"""
        SELECT 'return' event,e.id event_id,l.id line_id,e.created occurred,{return_ref} reference,
               o.id invoice_id,{invoice_ref} invoice,COALESCE(c.name,'Walk-in customer') counterparty,i.entered_by,
               a.staff_name recorded_by,p.name item,p.sku,b.lot batch,l.quantity,l.stock_change,
               l.quantity*l.price amount,NULL method,NULL bank
        FROM invoice_returns e {invoice_join}
        JOIN invoice_return_lines l ON l.return_id=e.id JOIN products p ON p.id=l.product_id
        LEFT JOIN batches b ON b.id=l.batch_id
        LEFT JOIN activity_log a ON a.entity='invoice return' AND a.entity_id=e.id
        WHERE {where}{return_item}
        UNION ALL
        SELECT 'refund',e.id,0,e.created,printf('RF-%04d',e.id),o.id,{invoice_ref},
               COALESCE(c.name,'Walk-in customer'),i.entered_by,a.staff_name,NULL,NULL,NULL,NULL,
               NULL,e.amount,e.method,b.name
        FROM invoice_refunds e {invoice_join}
        LEFT JOIN cash_accounts b ON b.id=e.cash_account_id AND b.kind='bank'
        LEFT JOIN activity_log a ON a.entity='invoice refund' AND a.entity_id=e.id
        WHERE {where}{refund_item}
        ORDER BY occurred DESC,event,event_id DESC,line_id
    """,args*2)


def empty_return_totals():
    return {"returns":0,"quantity":0,"return_value":0,"refunds":0,"refund_value":0}


def returns_report(db, kind, start, end, interval, item, contact, offset, page_size):
    totals = empty_return_totals()
    grouped = {}
    seen_returns = set()
    length = 0
    details = []
    for row in return_events(db,kind,start,end,item,contact):
        period = bucket(row["occurred"],interval)
        if period not in grouped:
            grouped[period] = dict(empty_return_totals(),period=period)
        changes = {}
        if row["event"] == "return":
            if row["event_id"] not in seen_returns:
                seen_returns.add(row["event_id"])
                changes["returns"] = 1
            changes["quantity"] = row["quantity"]
            changes["return_value"] = row["amount"]
        else:
            changes = {"refunds":1,"refund_value":row["amount"]}
        for key,value in changes.items():
            grouped[period][key] += value
            totals[key] += value
        if page_size is None or offset <= length < offset+page_size:
            details.append(dict(row))
        length += 1
    return {"totals":totals,"periods":[grouped[key] for key in sorted(grouped,reverse=True)],
            "details":details,"detail_count":length,"offset":offset,"page_size":page_size,"item_filtered":item is not None}


def inventory_report(db, start, end, interval, item, category, stock, offset, page_size):
    products = {product["id"]:product for product in stock if
                (item is None or product["id"]==item) and
                (not category or product["category"].casefold()==category.casefold())}
    totals = {"products":len(products),"available":sum(p["available"] for p in products.values()),
              "low":sum(p["available"]<=p["reorder"] for p in products.values())}
    grouped = defaultdict(lambda:{"received":0,"sold":0,"adjusted":0,"returns":0})
    bounds = (start,end+"T~")
    movements = db.execute("""
        SELECT b.product_id,p.created occurred,l.quantity quantity,'received' kind
        FROM purchase_lines l JOIN purchases p ON p.id=l.purchase_id JOIN batches b ON b.id=l.batch_id
        WHERE p.created BETWEEN ? AND ?
        UNION ALL
        SELECT l.product_id,o.completed_at,l.quantity,'sold'
        FROM order_lines l JOIN orders o ON o.id=l.order_id
        WHERE o.status IN ('paid','credit') AND o.completed_at BETWEEN ? AND ?
        UNION ALL
        SELECT b.product_id,a.created,a.change,'adjusted'
        FROM adjustments a JOIN batches b ON b.id=a.batch_id WHERE a.created BETWEEN ? AND ?
        UNION ALL
        SELECT l.product_id,r.created,l.stock_change,'returns'
        FROM invoice_return_lines l JOIN invoice_returns r ON r.id=l.return_id
        WHERE l.stock_change<>0 AND r.created BETWEEN ? AND ?
    """,bounds*4)
    for row in movements:
        if row["product_id"] in products:
            key = (bucket(row["occurred"],interval),row["product_id"])
            grouped[key][row["kind"]] += row["quantity"]
    details = []
    for period,identifier in sorted(grouped,key=lambda key:(-date.fromisoformat(key[0]).toordinal(),
                                                          products[key[1]]["name"].casefold(),key[1])):
        product = products[identifier]
        row = grouped[(period,identifier)]
        details.append(dict(period=period,item=product["name"],sku=product["sku"],item_id=identifier,
                            net=row["received"]-row["sold"]+row["adjusted"]+row["returns"],**row))
    return {"totals":totals,"stock":list(products.values()),"detail_count":len(details),
            "details":details if page_size is None else details[offset:offset+page_size],
            "offset":offset,"page_size":page_size}


def run(db, filters, today, stock_lookup, *, all_rows=False):
    kind = filters.get("type","sales")
    interval = filters.get("interval","day")
    if kind not in REPORTS or interval not in INTERVALS:
        raise ValueError("Choose a valid report and period grouping.")
    start,end = date_range(filters,today)
    item = filter_id(filters.get("item"))
    raw_offset = "0" if all_rows else filters.get("offset","0")
    offset = filter_id(raw_offset) if raw_offset != "0" else 0
    page_size = None if all_rows else PAGE_SIZE
    if kind == "inventory":
        report = inventory_report(db,start,end,interval,item,filters.get("category",""),stock_lookup(),offset,page_size)
    elif kind in RETURN_REPORTS:
        report = returns_report(db,kind,start,end,interval,item,filters.get("contact"),offset,page_size)
    else:
        report = transactions_report(db,kind,start,end,interval,item,filters.get("contact"),offset,page_size)
    return dict(type=kind,start=start,end=end,interval=interval,**report)
