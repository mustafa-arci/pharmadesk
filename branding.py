import base64
import binascii
import json
import re
import struct
import zlib

PNG_PREFIX = "data:image/png;base64,"
MAX_LOGO_BYTES = 450_000
MAX_LOGO_SIDE = 320


def initialize(db):
    db.execute("""
        CREATE TABLE IF NOT EXISTS pharmacy_profile(
            id INTEGER PRIMARY KEY CHECK(id=1), name TEXT NOT NULL, address TEXT NOT NULL,
            phone TEXT NOT NULL, logo BLOB)
    """)
    db.execute("""INSERT OR IGNORE INTO pharmacy_profile(id,name,address,phone)
                  VALUES (1,'Retail pharmacy','Pakistan','')""")
    db.execute("""CREATE TABLE IF NOT EXISTS print_settings(
        id INTEGER PRIMARY KEY CHECK(id=1), font TEXT NOT NULL, color TEXT NOT NULL,
        invoice_text TEXT NOT NULL, ledger_text TEXT NOT NULL, return_text TEXT NOT NULL, promotion TEXT NOT NULL)""")
    db.execute("""INSERT OR IGNORE INTO print_settings(id,font,color,invoice_text,ledger_text,return_text,promotion) VALUES (
        1,'system','#24202c','Please keep this invoice for your records.',
        'Contact the pharmacy if any invoice or payment needs correction.',
        'Please keep this return note with the original invoice.','Powered by Pharmadesk')""")


PRINT_SIZES = ("50","80","a4","a5")
PRINT_STYLES = ("classic","bold","elegant","traditional")
PRINT_VISIBILITY = ("logo","address","phone","barcode","signatures")
PRINT_OPTIONS = {"invoice_size":PRINT_SIZES,"ledger_size":("a4","a5"),"sale_template":("normal","doctor")}


def migrate_print_defaults(db):
    db.execute("""ALTER TABLE print_settings
        ADD COLUMN IF NOT EXISTS invoice_size TEXT NOT NULL DEFAULT '80',
        ADD COLUMN IF NOT EXISTS ledger_size TEXT NOT NULL DEFAULT 'a4',
        ADD COLUMN IF NOT EXISTS sale_template TEXT NOT NULL DEFAULT 'normal',
        ADD COLUMN IF NOT EXISTS layouts TEXT NOT NULL DEFAULT '{}'""")


def print_defaults(db):
    return dict(db.execute("SELECT invoice_size,ledger_size,sale_template FROM print_settings WHERE id=1").fetchone())


def print_layouts(db):
    return json.loads(db.execute("SELECT layouts FROM print_settings WHERE id=1").fetchone()[0])


def validated_layouts(layouts):
    if not isinstance(layouts,dict) or set(layouts)-set(PRINT_SIZES):
        raise ValueError("Choose a supported layout paper size.")
    result={}
    for size,layout in layouts.items():
        if not isinstance(layout,dict):
            raise ValueError("Choose valid layout settings.")
        style=layout.get("style","classic")
        scale=layout.get("scale",100)
        font=layout.get("font","")
        colors={key:layout.get(key,"") for key in ("primary","secondary")}
        if style not in PRINT_STYLES or font not in ("","system","sans","serif","mono"):
            raise ValueError("Choose an available print design and font.")
        if type(scale) is not int or not 80<=scale<=125:
            raise ValueError("Choose a print text scale from 80% to 125%.")
        if any(not isinstance(value,str) or value and not re.fullmatch(r"#[0-9A-Fa-f]{6}",value) for value in colors.values()):
            raise ValueError("Choose valid print colors.")
        fields={key:layout.get(key,"") for key in ("title","footer","header","terms")}
        if any(not isinstance(value,str) or len(value)>240 for value in fields.values()):
            raise ValueError("Use up to 240 characters in each layout text field.")
        show=layout.get("show",{})
        if not isinstance(show,dict) or set(show)-set(PRINT_VISIBILITY) or any(type(value) is not bool for value in show.values()):
            raise ValueError("Choose valid print visibility options.")
        result[size]={"style":style,"scale":scale,"font":font,**colors,**fields,"show":show}
    return result


def get(db):
    row = db.execute("SELECT name,address,phone,logo FROM pharmacy_profile WHERE id=1").fetchone()
    return {"name":row["name"],"address":row["address"],"phone":row["phone"],
            "logo":PNG_PREFIX+base64.b64encode(row["logo"]).decode("ascii") if row["logo"] else None,
            "print_settings":dict(db.execute("""SELECT font,color,invoice_text,ledger_text,return_text,promotion,invoice_size,ledger_size,sale_template
                                               FROM print_settings WHERE id=1""").fetchone(),layouts=print_layouts(db))}


def save_print_settings(db, data):
    font,color = data.get("font"),data.get("color")
    if font not in ("system","sans","serif","mono"):
        raise ValueError("Choose an available print font.")
    if not isinstance(color,str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}",color):
        raise ValueError("Choose a valid print accent color.")
    fields=[]
    for key in ("invoice_text","ledger_text","return_text","promotion"):
        value=data.get(key)
        if not isinstance(value,str) or len(value.strip())>240:
            raise ValueError("Use up to 240 characters in each print text field.")
        fields.append(value.strip())
    saved = print_defaults(db)
    for key,options in PRINT_OPTIONS.items():
        value = data.get(key,saved[key])
        if value not in options:
            raise ValueError("Choose an available default paper size and sales template.")
        saved[key] = value
    db.execute("""UPDATE print_settings SET font=?,color=?,invoice_text=?,ledger_text=?,return_text=?,promotion=?,
                 invoice_size=?,ledger_size=?,sale_template=? WHERE id=1""",
               (font,color,*fields,*(saved[key] for key in PRINT_OPTIONS)))
    if "layouts" in data:
        db.execute("UPDATE print_settings SET layouts=? WHERE id=1",(json.dumps(validated_layouts(data["layouts"])),))
    return 1


def profile_text(data, key, limit, required=False):
    text = data.get(key)
    if not isinstance(text,str):
        raise ValueError(f"Enter a valid pharmacy {key}.")
    text = text.strip()
    if len(text)>limit or required and not text:
        raise ValueError(f"Enter a pharmacy {key} using up to {limit} characters.")
    return text


def checked_image(value):
    if not isinstance(value,str) or not value.startswith(PNG_PREFIX) or len(value)>len(PNG_PREFIX)+600_000:
        raise ValueError("Choose a valid pharmacy logo.")
    try:
        image = base64.b64decode(value[len(PNG_PREFIX):],validate=True)
        check_png(image)
    except (binascii.Error, struct.error, zlib.error, ValueError):
        raise ValueError("The logo could not be read. Choose a PNG, JPEG, or WebP image and try again.") from None
    return image


def check_png(image):
    if not image.startswith(b"\x89PNG\r\n\x1a\n") or len(image)>MAX_LOGO_BYTES:
        raise ValueError("Invalid PNG signature or size")
    offset = 8
    compressed = bytearray()
    end_found = False
    while offset+12<=len(image):
        length,kind = struct.unpack_from(">I4s",image,offset)
        last = offset+8+length
        if last+4>len(image):
            raise ValueError("Truncated PNG chunk")
        content = image[offset+8:last]
        checksum = struct.unpack_from(">I",image,last)[0]
        if zlib.crc32(kind+content) != checksum:
            raise ValueError("Invalid PNG checksum")
        if offset == 8:
            if kind!=b"IHDR" or length!=13:
                raise ValueError("Missing PNG header")
            width,height,depth,color,compression,filter_type,interlace = struct.unpack(">2I5B",content)
            if not(0<width<=MAX_LOGO_SIDE and 0<height<=MAX_LOGO_SIDE and
                   depth==8 and color in (2,6) and not(compression or filter_type or interlace)):
                raise ValueError("Unsupported PNG image")
            stride = width*(3 if color==2 else 4)+1
        elif kind == b"IDAT":
            compressed.extend(content)
        elif kind == b"IEND":
            end_found = length==0 and last+4==len(image)
            break
        elif kind == b"IHDR" or kind in (b"acTL",b"fcTL",b"fdAT"):
            raise ValueError("Unsupported PNG chunk")
        offset = last+4
    if not end_found or not compressed:
        raise ValueError("Incomplete PNG")
    inflater = zlib.decompressobj()
    pixels = inflater.decompress(compressed,stride*height+1)
    if not inflater.eof or inflater.unused_data or len(pixels)!=stride*height or any(byte>4 for byte in pixels[::stride]):
        raise ValueError("Invalid PNG pixels")


def save(db, data):
    fields = (
        profile_text(data,"name",100,required=True),
        profile_text(data,"address",350),
        profile_text(data,"phone",60),
    )
    if "logo" in data:
        logo = checked_image(data["logo"]) if data["logo"] is not None else None
        db.execute("UPDATE pharmacy_profile SET name=?,address=?,phone=?,logo=? WHERE id=1",(*fields,logo))
    else:
        db.execute("UPDATE pharmacy_profile SET name=?,address=?,phone=? WHERE id=1",fields)
    return 1
