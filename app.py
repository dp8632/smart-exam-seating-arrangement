import streamlit as st
import pandas as pd
from llm_utils import generate_students_csv, generate_rooms_csv
from seating import assign_seating

try:
    st.title("Exam Seating Arrangement Generator")

    # --- User Inputs ---
    st.subheader("Enter Details in Natural Language")
    students_prompt = st.text_area("Students Prompt", 
        "20 MScAIM students(2548501-2548520), 10 MCA students(2548601-2548610), 8 DS Students(2548701-2548708). 2548509 & 2548605 need access")
    rooms_prompt = st.text_area("Rooms Prompt", "1 room with 10 rows and 4 columns")

    if st.button("Generate Seating Arrangement Chart"):
        flag = 0
        i = 0
        while(flag == 0 and i < 9):
            students_csv = generate_students_csv(students_prompt)
            rooms_csv = generate_rooms_csv(rooms_prompt)

            with open("students.csv", "w") as f:
                f.write(students_csv)
            with open("rooms.csv", "w") as f:
                f.write(rooms_csv)
            
            students = pd.read_csv("students.csv")
            rooms = pd.read_csv("rooms.csv")

            if len(students) > len(rooms):
                flag = 0
                i += 1
            elif ['id', 'course', 'needs_access'] != list(students.columns):
                flag = 0
                i += 1
            elif ['room_id', 'seat_id', 'row', 'col', 'accessible'] != list(rooms.columns):
                flag = 0
                i += 1
            else:
                flag = 1



        if students_csv and rooms_csv and flag == 1:
            # Load uploaded files
            students = pd.read_csv("students.csv")
            rooms = pd.read_csv("rooms.csv")

            # in rooms, set accessible of first row to 1, others to 0
            rooms['accessible'] = (rooms['row'] == 1).astype(int)



            # Show input preview
            st.subheader("Students Preview")
            st.dataframe(students.head())

            st.subheader("Rooms Preview")
            st.dataframe(rooms.head())

            # Generate seating
            # st.subheader("Generated Seating Plan")
            assignments = assign_seating(students, rooms, lookahead=20)

            df_out = pd.DataFrame(assignments)
            # st.dataframe(df_out)

            # Visualize room layout
            for room_id in sorted(df_out['room_id'].unique()):
                st.markdown(f"### Room {room_id}")
                sub = df_out[df_out['room_id'] == room_id].copy()
                max_row = int(sub['row'].max())
                max_col = int(sub['col'].max())
                grid = [["" for _ in range(max_col)] for _ in range(max_row)]
                for _, r in sub.iterrows():
                    ridx = int(r['row']) - 1
                    cidx = int(r['col']) - 1
                    if pd.isna(r['student_id']):
                        grid[ridx][cidx] = "Empty"
                    else:
                        grid[ridx][cidx] = f"{int(r['student_id'])}\n({r['course']})"
                st.table(pd.DataFrame(grid))

            # Download button
            csv_out = df_out.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="Download Seating Plan CSV",
                data=csv_out,
                file_name="seating_plan.csv",
                mime="text/csv"
            )
        else:
            st.subheader("Failed to generate valid CSVs after multiple attempts. Please refine your prompts and try again.")
except Exception as e:
    st.subheader(f"There is something with the input prompt or the model didn't generate well, please try again.")