import json
import struct
import os

# ==============================================================
# Load Schema
# ==============================================================

def load_schema(path="TP02/schema.json"):
    with open(path, "r") as f:
        return json.load(f)

def get_table_schema(table_name, schema):
    for table in schema:
        if table["table_name"] == table_name:
            return table
    raise ValueError("Table not found: " + table_name)


# ==============================================================
# Compute record size
# ==============================================================

def compute_record_size(table):
    size = 0
    for col in table["fields"]:
        t = col["type"]
        if t == "int": size += 4
        elif t == "float": size += 4
        elif t.startswith("char"):
            size += int(t[5:-1])
        elif t.startswith("varchar"):
            size += 1 + int(t[8:-1])
    return size


# ==============================================================
# Encode record (dict → bytes)
# ==============================================================

def encode_record(record, table_name, schema) -> bytes:
    table = get_table_schema(table_name, schema)
    binary = b""

    for col in table["fields"]:
        name = col["name"]
        t = col["type"]
        value = record[name]

        if t == "int":
            binary += struct.pack("i", value)

        elif t == "float":
            binary += struct.pack("f", value)

        elif t.startswith("char"):
            n = int(t[5:-1])
            encoded = value.encode()
            binary += encoded.ljust(n, b"\x00")

        elif t.startswith("varchar"):
            n = int(t[8:-1])
            encoded = value.encode()
            length = len(encoded)
            binary += struct.pack("B", length)
            binary += encoded.ljust(n, b"\x00")

    return binary


# ==============================================================
# Decode record (bytes → dict)
# ==============================================================

def decode_record(data, table_name, schema) -> dict:
    table = get_table_schema(table_name, schema)
    record = {}
    offset = 0

    for col in table["fields"]:
        name, t = col["name"], col["type"]

        if t == "int":
            record[name] = struct.unpack_from("i", data, offset)[0]
            offset += 4

        elif t == "float":
            record[name] = struct.unpack_from("f", data, offset)[0]
            offset += 4

        elif t.startswith("char"):
            n = int(t[5:-1])
            raw = data[offset:offset+n]
            record[name] = raw.rstrip(b"\x00").decode()
            offset += n

        elif t.startswith("varchar"):
            n = int(t[8:-1])
            length = data[offset]
            offset += 1
            raw = data[offset:offset+n]
            record[name] = raw[:length].decode()
            offset += n

    return record


# ==============================================================
# Insert record into heap file
# ==============================================================

def insert_structured_record(table_name, schema, record):
    table = get_table_schema(table_name, schema)
    encoded = encode_record(record, table_name, schema)

    with open(table["file_name"], "ab") as f:
        f.write(encoded)


# ==============================================================
# Read all records from heap file
# ==============================================================

def read_all_structured_records(table_name, schema):
    table = get_table_schema(table_name, schema)
    file = table["file_name"]

    if not os.path.exists(file):
        return []

    size = compute_record_size(table)
    records = []

    with open(file, "rb") as f:
        while True:
            chunk = f.read(size)
            if not chunk or len(chunk) < size:
                break
            records.append(decode_record(chunk, table_name, schema))

    return records


# ==============================================================
# Parse SELECT query
# ==============================================================

def parse_select_query(query, schema):
    query = query.strip().rstrip(";")

    fields_raw = query.split("SELECT")[1].split("FROM")[0].strip()
    fields = ["*"] if fields_raw == "*" else [f.strip() for f in fields_raw.split(",")]

    table = query.split("FROM")[1].split("WHERE")[0].strip()

    condition = None
    if "WHERE" in query:
        cond_raw = query.split("WHERE")[1].strip()
        field, value = cond_raw.split("=")
        field = field.strip()
        value = value.strip().strip("'")

        # Type casting
        for col in get_table_schema(table, schema)["fields"]:
            if col["name"] == field:
                if col["type"] == "int":
                    value = int(value)
                elif col["type"] == "float":
                    value = float(value)

        condition = {"field": field, "value": value}

    return {"fields": fields, "table": table, "condition": condition}


# ==============================================================
# Parse INSERT query
# ==============================================================

def parse_insert_query(query, schema):
    query = query.strip().rstrip(";")

    left, right = query.split("VALUES")

    table = left.split("INTO")[1].split("(")[0].strip()

    fields = [x.strip() for x in left.split("(")[1].split(")")[0].split(",")]
    values_raw = [x.strip().strip("'") for x in right.split("(")[1].split(")")[0].split(",")]

    table_schema = get_table_schema(table, schema)
    values = []

    for f, v in zip(fields, values_raw):
        col_type = next(c["type"] for c in table_schema["fields"] if c["name"] == f)

        if col_type == "int":
            v = int(v)
        elif col_type == "float":
            v = float(v)

        values.append(v)

    return {"table": table, "fields": fields, "values": values}


# ==============================================================
# Execute SQL-like query
# ==============================================================

def execute_query(query, schema):

    if query.upper().startswith("SELECT"):
        q = parse_select_query(query, schema)
        data = read_all_structured_records(q["table"], schema)

        if q["condition"]:
            f, v = q["condition"]["field"], q["condition"]["value"]
            data = [r for r in data if r[f] == v]

        if q["fields"] != ["*"]:
            data = [{f: r[f] for f in q["fields"]} for r in data]

        return data

    elif query.upper().startswith("INSERT"):
        q = parse_insert_query(query, schema)
        record = dict(zip(q["fields"], q["values"]))
        insert_structured_record(q["table"], schema, record)
        return "Record inserted successfully."

    else:
        return "Unsupported query."