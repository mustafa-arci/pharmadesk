import base64
import io
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, LongTable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

PAGE = landscape(A4)
MARGIN = 32
WIDTH = PAGE[0] - 2 * MARGIN
INK = colors.HexColor("#211b35")
MUTED = colors.HexColor("#59546b")
PALE = colors.HexColor("#f5f3fa")
RULE = colors.HexColor("#e5e0ed")
TITLES = {
    "sales":"Sales report", "purchases":"Purchase report", "inventory":"Inventory report",
    "sales-returns":"Sales returns report", "purchase-returns":"Purchase returns report",
    "profit-loss":"Profit and loss statement",
}


def register_fonts():
    directory = Path("/usr/share/fonts/truetype/dejavu")
    regular,bold = (directory/name for name in ("DejaVuSans.ttf","DejaVuSans-Bold.ttf"))
    if regular.is_file() and bold.is_file():
        pdfmetrics.registerFont(TTFont("PharmacyRegular",str(regular)))
        pdfmetrics.registerFont(TTFont("PharmacyBold",str(bold)))
        return "PharmacyRegular","PharmacyBold"
    return "Helvetica","Helvetica-Bold"


REGULAR,BOLD = register_fonts()


def money(value):
    whole,cents = divmod(abs(value),100)
    return f"{'-' if value<0 else ''}Rs {whole:,}.{cents:02d}"


def day(value):
    return date.fromisoformat(value[:10]).strftime("%d %b %Y") if value else "-"


def period(value, interval):
    if interval == "month":
        return date.fromisoformat(value).strftime("%B %Y")
    if interval == "week":
        end = date.fromisoformat(value) + timedelta(days=6)
        return f"{day(value)} to {day(end.isoformat())}"
    return day(value)


def text(value):
    return escape(str(value if value is not None else "-")).replace("\n","<br/>")


def source_filters(db, params, report):
    tags = [("Dates",f"{day(report['start'])} to {day(report['end'])}"),
            ("Grouped",{"day":"Daily","week":"Weekly","month":"Monthly"}[report["interval"]])]
    if report["type"] == "profit-loss":
        return tags
    if report["type"] == "inventory":
        tags.append(("Category",params.get("category") or "All categories"))
    else:
        sales = report["type"] in ("sales","sales-returns")
        label = "Customer" if sales else "Supplier"
        contact = params.get("contact")
        if contact == "walk-in":
            name = "Walk-in customers"
        elif contact:
            row = db.execute("SELECT name FROM contacts WHERE id=? AND kind=?",
                             (contact,label.lower())).fetchone()
            name = row["name"] if row else f"ID {contact}"
        else:
            name = "All customers" if sales else "All suppliers"
        tags.append((label,name))
    item = params.get("item")
    if item:
        row = db.execute("SELECT name,sku FROM products WHERE id=?",(item,)).fetchone()
        name = f"{row['name']} ({row['sku']})" if row else f"ID {item}"
    else:
        name = "All items"
    tags.append(("Item",name))
    return tags


class ReportDocument:
    def __init__(self, profile, title, generated):
        self.profile = profile
        self.title = title
        self.generated = generated
        self.story = []
        self.accent = colors.HexColor(profile["print_settings"]["color"])
        self.styles = {}
        for name,size,leading,font,color in (
            ("title",25,32,BOLD,INK), ("section",13,18,BOLD,INK), ("shop",11,15,BOLD,INK),
            ("meta",8,12,REGULAR,MUTED), ("card",15,20,BOLD,INK), ("label",8,12,BOLD,MUTED),
            ("cell",8,11,REGULAR,INK), ("head",8,11,BOLD,colors.white),
        ):
            self.styles[name] = ParagraphStyle(name,fontName=font,fontSize=size,leading=leading,textColor=color,
                                               splitLongWords=True,keepWithNext=name=="section")
        self.styles["number"] = ParagraphStyle("number",parent=self.styles["cell"],alignment=TA_RIGHT)
        self.styles["number-head"] = ParagraphStyle("number-head",parent=self.styles["head"],alignment=TA_RIGHT)

    def paragraph(self, value, style="cell"):
        return Paragraph(text(value),self.styles[style])

    def cell_with_detail(self, value, detail=None):
        primary = self.paragraph(value)
        return [primary,self.paragraph(detail,"meta")] if detail else primary

    def header(self, tags):
        shop = self.paragraph(self.profile["name"],"shop")
        contact = " | ".join(filter(None,(self.profile["address"].strip(),self.profile["phone"].strip())))
        identity = [shop,self.paragraph(contact,"meta")] if contact else [shop]
        if self.profile["logo"]:
            blob = base64.b64decode(self.profile["logo"].split(",",1)[1])
            width,height = ImageReader(io.BytesIO(blob)).getSize()
            scale = min(34/width,28/height)
            logo = Image(io.BytesIO(blob),width=width*scale,height=height*scale)
            banner = Table([[logo,identity]],colWidths=[44,WIDTH-44],hAlign="LEFT")
            banner.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"MIDDLE"),
                                       ("LEFTPADDING",(0,0),(-1,-1),0),
                                       ("TOPPADDING",(0,0),(-1,-1),0)]))
            self.story.append(banner)
        else:
            self.story.extend(identity)
        self.story.extend([Spacer(1,10),self.paragraph(self.title,"title"),Spacer(1,9)])
        metadata = "  |  ".join(f"{label}: {value}" for label,value in tags)
        self.story.extend([self.paragraph(metadata,"meta"),Spacer(1,12)])

    def cards(self, items):
        cells = [[self.paragraph(label,"label"),self.paragraph(value,"card")] for label,value in items]
        cards = Table([cells],colWidths=[WIDTH/len(items)]*len(items))
        cards.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(-1,-1),PALE),("LINEBELOW",(0,0),(-1,-1),1.2,self.accent),
            ("TOPPADDING",(0,0),(-1,-1),8),("BOTTOMPADDING",(0,0),(-1,-1),8),
            ("LEFTPADDING",(0,0),(-1,-1),10),
        ]))
        self.story.extend([cards,Spacer(1,15)])

    def section(self, title, columns, widths, rows, numerical=(), note=None):
        self.story.append(self.paragraph(title,"section"))
        if note:
            paragraph = Paragraph(text(note),ParagraphStyle("section-note",parent=self.styles["meta"],keepWithNext=True))
            self.story.append(paragraph)
        self.story.append(Spacer(1,5))
        if not rows:
            self.story.extend([self.paragraph("No matching records.","meta"),Spacer(1,12)])
            return
        data = [[self.paragraph(label,"number-head" if index in numerical else "head")
                 for index,label in enumerate(columns)]]
        for row in rows:
            data.append([value if isinstance(value,(Paragraph,list)) else
                         self.paragraph(value,"number" if column in numerical else "cell")
                         for column,value in enumerate(row)])
        table = LongTable(data,colWidths=[WIDTH*fraction/sum(widths) for fraction in widths],
                          repeatRows=1,hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(-1,0),INK),("VALIGN",(0,0),(-1,-1),"TOP"),
            ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,PALE]),
            ("LINEBELOW",(0,0),(-1,0),1.3,self.accent),("LINEBELOW",(0,1),(-1,-1),.3,RULE),
            ("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5),
            ("LEFTPADDING",(0,0),(-1,-1),6),("RIGHTPADDING",(0,0),(-1,-1),6),
        ]))
        self.story.extend([table,Spacer(1,15)])

    def output(self):
        stream = io.BytesIO()
        doc = SimpleDocTemplate(stream,pagesize=PAGE,leftMargin=MARGIN-6,rightMargin=MARGIN-6,
                                topMargin=39,bottomMargin=35,title=self.title,author=self.profile["name"])

        def page(canvas, document):
            canvas.setStrokeColor(self.accent)
            canvas.setLineWidth(1.2)
            canvas.line(MARGIN,PAGE[1]-25,PAGE[0]-MARGIN,PAGE[1]-25)
            canvas.setStrokeColor(RULE)
            canvas.setLineWidth(.5)
            canvas.line(MARGIN,29,PAGE[0]-MARGIN,29)
            canvas.setFillColor(MUTED)
            canvas.setFont(REGULAR,8)
            canvas.drawString(MARGIN,16,f"{self.title} | Generated {self.generated} PKT")
            canvas.drawRightString(PAGE[0]-MARGIN,16,f"Page {document.page}")

        doc.build(self.story,onFirstPage=page,onLaterPages=page)
        return stream.getvalue()


def invoices(doc, report):
    sales = report["type"]=="sales"
    totals = report["totals"]
    doc.cards([("Sales value" if sales else "Purchase value",money(totals["total"])),
               ("Invoices",f"{totals['invoices']:,}"),("Units",f"{totals['quantity']:,}")])
    doc.section("Summary by period",["Period","Invoices","Units","Amount"],[2,1,1,1.2],[
        (period(row["period"],report["interval"]),f"{row['invoices']:,}",f"{row['quantity']:,}",money(row["total"]))
        for row in report["periods"]
    ],(1,2,3), "Invoice value at completion" if sales else "Invoice value on receipt")
    doc.section("Invoice lines",["Date","Invoice","Customer" if sales else "Supplier","Item","Units","Unit price","Amount"],
                [10,15,19,26,7,11,12],[
        (day(row["occurred"]),doc.cell_with_detail(row["reference"],"Entered by "+(row["entered_by"] or "Unavailable")),
         row["counterparty"],doc.cell_with_detail(row["item"],row["sku"]+(f" | Batch {row['batch']}" if row["batch"] else "")),
         f"{row['quantity']:,}",money(row["unit_price"]),money(row["total"])) for row in report["details"]
    ],(4,5,6))


def stock(doc, report):
    totals = report["totals"]
    doc.cards([("Products",f"{totals['products']:,}"),("Available now",f"{totals['available']:,}"),("Low stock",f"{totals['low']:,}")])
    doc.section("Stock movement",["Period","Item","Received","Sold","Adjusted","Returns","Net change"],[17,29,11,9,11,10,13],[
        (period(row["period"],report["interval"]),doc.cell_with_detail(row["item"],row["sku"]),
         *(f"{row[key]:,}" for key in ("received","sold","adjusted","returns","net"))) for row in report["details"]
    ],(2,3,4,5,6))
    doc.section("Current stock",["Item","Category","In stock","Reserved","Available","Earliest expiry"],[28,24,11,11,11,15],[
        (doc.cell_with_detail(row["name"],row["sku"]),row["category"],
         f"{row['stock']:,}",f"{row['reserved']:,}",f"{row['available']:,}",day(row["expiry"])) for row in report["stock"]
    ],(2,3,4),"Current quantities for the selected items")


def returns_and_refunds(doc, report):
    sales = report["type"]=="sales-returns"
    totals = report["totals"]
    doc.cards([("Total returns",money(totals["return_value"])),("Return notes",f"{totals['returns']:,}"),
               ("Units returned",f"{totals['quantity']:,}"),("Total refunds",money(totals["refund_value"])),
               ("Refunds",f"{totals['refunds']:,}")])
    note = "Amounts are grouped by the date each return or refund was recorded."
    if report["item_filtered"]:
        note += " The item filter counts matching return lines. Each related invoice refund is shown in full once per payment."
    doc.section("Returns and refunds by period",["Period","Return notes","Units","Return value","Refunds","Refund value"],
                [23,13,12,20,12,20],[
        (period(row["period"],report["interval"]),f"{row['returns']:,}",f"{row['quantity']:,}",
         money(row["return_value"]),f"{row['refunds']:,}",money(row["refund_value"])) for row in report["periods"]
    ],(1,2,3,4,5),note)
    rows = []
    for row in report["details"]:
        if row["item"]:
            item = doc.cell_with_detail(row["item"], row["sku"]+(f" | Batch {row['batch']}" if row["batch"] else ""))
        else:
            item = " | ".join(filter(None,(row["method"],row["bank"]))) or "-"
        invoice = f"Invoice {row['invoice']}" if row["invoice_id"] else "Open return"
        reference = f"{invoice} | Entered by {row['entered_by'] or 'Unavailable'}"
        rows.append((day(row["occurred"]),row["event"].title(),doc.cell_with_detail(row["reference"],reference),
                     row["counterparty"],item,"-" if row["quantity"] is None else f"{row['quantity']:,}",
                     money(row["amount"]),row["recorded_by"] or "Unavailable"))
    doc.section("Return and refund activity",["Date","Type","Reference","Customer" if sales else "Supplier",
                "Item or payment method","Units","Amount","Recorded by"],[9,8,18,15,21,6,11,12],rows,(5,6))


def percent(value):
    return "-" if value is None else f"{value:.1f}%"


def profit_loss(doc, report):
    totals = report["totals"]
    doc.cards([("Net sales",money(totals["net_sales"])),("Gross profit",money(totals["gross_profit"])),
               ("Gross margin",percent(totals["gross_margin"])),
               ("Net profit" if totals["net_profit"]>=0 else "Net loss",money(totals["net_profit"])),
               ("Net margin",percent(totals["net_margin"]))])
    rows = []
    for line in report["statement"]:
        style = "shop" if line.get("total") else "cell"
        rows.append((line["section"],Paragraph(text(line["label"]),doc.styles[style]),
                     Paragraph(text(money(line["amount"])),ParagraphStyle("amount",parent=doc.styles[style],alignment=TA_RIGHT))))
    doc.section("Statement",["Section","Line","Amount"],[2,4,1.4],rows,(2,),
                "Sales are counted when completed and cost of goods sold uses the batch cost reserved for each sale. "
                "Stock purchases appear through cost of goods sold, not as expenses.")
    doc.section("Profit by period",["Period","Net sales","Cost of goods","Gross profit","Other income","Expenses","Net profit"],
                [20,13,13,13,12,13,13],[
        (period(row["period"],report["interval"]),money(row["net_sales"]),money(row["cogs"]),money(row["gross_profit"]),
         money(row["other_income"]),money(row["expenses"]+row["stock_loss"]),money(row["net_profit"])) for row in report["periods"]
    ],(1,2,3,4,5,6))


def render(report, tags, profile, generated):
    doc = ReportDocument(profile,TITLES[report["type"]],generated)
    doc.header(tags)
    if report["type"] == "profit-loss":
        profit_loss(doc,report)
    elif report["type"] == "inventory":
        stock(doc,report)
    elif report["type"] in ("sales-returns","purchase-returns"):
        returns_and_refunds(doc,report)
    else:
        invoices(doc,report)
    return doc.output()
