from groq import Groq
import re

def clean_csv_output(raw: str) -> str:
    # This function ensures that the LLM output is strictly CSV by removing extra text.
    # Extract only CSV-like lines (must contain commas)
    lines = raw.strip().split("\n")
    csv_lines = [line for line in lines if "," in line]

    # Remove Markdown formatting if present (like ```csv ... ```)
    csv_text = "\n".join(csv_lines)
    csv_text = re.sub(r"^```.*$", "", csv_text, flags=re.MULTILINE)
    csv_text = re.sub(r"```$", "", csv_text, flags=re.MULTILINE)

    return csv_text.strip()

# Initialize Groq client
client = Groq(api_key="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")

def generate_students_csv(user_input: str) -> str:
    # Generate students.csv content from user natural language input.
    prompt = f"""
    You are a CSV generator. Based on the user description, generate a CSV file with the following format:
    id,course,needs_access
    Ensure correct id ranges, course assignment, and mark needs_access 1 for specified id and 0 for others.
    don't forget to clearly specify column names in output.

    User input: "{user_input}"

    Only output the CSV content without any extra text.
    """
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0
    )
    raw = response.choices[0].message.content.strip()
    return clean_csv_output(raw)

def generate_rooms_csv(user_input: str) -> str:
    """Generate rooms.csv content from user natural language input."""
    prompt = f"""
    You are a CSV generator. Based on the user description, generate a CSV file with the following format:
    room_id,seat_id, row,col,accessible
    For "accessible" column: put value 1 for all the seats in the first row of classroom, and 0 for all other seats.
    don't forget to clearly specify column names in output.

    User input: "{user_input}"
    
    Only output the CSV content without any extra text.
    """
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0
    )
    raw = response.choices[0].message.content.strip()
    return clean_csv_output(raw)


