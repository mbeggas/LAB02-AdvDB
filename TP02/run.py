from index import execute_query, load_schema

schema = load_schema()

# Insert some records
print(execute_query("INSERT INTO Employee (id, name, salary) VALUES (1, 'Amine', 5000)", schema))
print(execute_query("INSERT INTO Employee (id, name, salary) VALUES (2, 'Sara', 6500)", schema))
print(execute_query("INSERT INTO Employee (id, name, salary) VALUES (3, 'Ali', 4000)", schema))

# Select all
print("\nAll employees:")
print(execute_query("SELECT * FROM Employee", schema))

# Select with condition
print("\nEmployees with id=2:")
print(execute_query("SELECT name, salary FROM Employee WHERE id = 2", schema))
