
import csv

file_path = "evaluation/test_cases.csv"

with open(file_path, "r", encoding="utf-8-sig") as file:
    lines = (line for line in file if line.strip())
    data = list(csv.DictReader(lines))

def calculate_percentage(column, rows=None):
    if rows is None:
        rows = data

    values = [
        row[column].strip().lower()
        for row in rows
        if row[column].strip().lower() in ["yes", "no"]
    ]

    if len(values) == 0:
        return None

    return values.count("yes") / len(values) * 100


accuracy = calculate_percentage("correct")
short_sentences = calculate_percentage("under_10_words")
no_invented_facts = calculate_percentage("no_invented_facts")

# Unclear test cases: IDs 26 to 29
unclear_cases = [
    row for row in data
    if row["test_id"] in ["26", "27", "28", "29"]
]

clarification_rate = calculate_percentage(
    "clarification_requested", unclear_cases
)

# Calculate average response time
times = [
    float(row["response_time_seconds"])
    for row in data
    if row["response_time_seconds"].strip()
]

average_time = sum(times) / len(times) if times else None


print("\nAPHASIABRIDGE EVALUATION RESULTS")
print("--------------------------------")

def show_metric(name, value):
    if value is None:
        print(name + ": Not evaluated yet")
    else:
        print(name + ": " + str(round(value, 2)) + "%")


show_metric("Suggestion Accuracy", accuracy)
show_metric("Sentences with 10 or Fewer Words", short_sentences)
show_metric("No Invented Facts", no_invented_facts)
show_metric("Clarification Rate", clarification_rate)

if average_time is None:
    print("Average Response Time: Not evaluated yet")
else:
    print("Average Response Time:",
          round(average_time, 2), "seconds")
