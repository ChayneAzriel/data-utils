import csv
from collections import defaultdict

# === READ TABLES FROM CSV ===
wanted_tables = set()
def read_tables(tables_file):
        with open(tables_file, encoding='utf-8') as f:
            if tables_file.endswith('.csv'):
                reader = csv.reader(f)
                next(reader, None)  # skip header if present
                for row in reader:
                    if row: wanted_tables.add(row[0].strip().lower())
            else:
                for line in f:
                    t = line.strip()
                    if t and not t.startswith('#'):
                        wanted_tables.add(t.lower())

definitions = {}
conflicts = defaultdict(set)
#conflicts = set()
warnings_dict = defaultdict(list)

def read_def(definitions, conflicts, warnings_dict, definitions_file):
    with open(definitions_file, mode='r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)

        for row in reader:
            column = column = row['column'].strip().lower()
            definition = row['definition'].strip()

            # First time seeing this column
            if column not in definitions:
                definitions[column] = definition
                continue

            # Conflict found
            if definitions[column] != definition:
                conflicts[column].add(definition)

                # Keep definition clean (= first one)
                warnings_dict[column].append(
                    f"Duplicate definition"
                )
