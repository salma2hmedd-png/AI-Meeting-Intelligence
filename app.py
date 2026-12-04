import streamlit as st
import whisper
import tempfile
import os
import re
import json
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from google import genai

st.set_page_config(
    page_title="AI Meeting Intelligence",
    page_icon="🎙️",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background-color: #F4F7FC;
    color: #24344D;
}

/* Headings */
h1 {
    color: #172B4D;
    font-weight: 800;
}

h2, h3 {
    color: #24476B;
    font-weight: 700;
}

/* Upload Area */
div[data-testid="stFileUploader"] {
    background-color: #FFFFFF !important;
    border: 2px dashed #3984D6 !important;
    border-radius: 16px !important;
    padding: 20px !important;
}

/* Upload label */
div[data-testid="stFileUploader"] label {
    color: #172B4D !important;
    font-size: 18px !important;
    font-weight: 700 !important;
}

/* Text beside upload button */
div[data-testid="stFileUploaderDropzone"] span,
div[data-testid="stFileUploaderDropzone"] small {
    color: #172B4D !important;
    font-size: 16px !important;
    font-weight: 600 !important;
}

/* Browse files button */
div[data-testid="stFileUploader"] button {
    background-color: #246BCE !important;
    color: white !important;
    font-size: 16px !important;
    font-weight: 700 !important;
    border-radius: 9px !important;
}

/* Text fields */
.stTextInput input,
.stTextArea textarea {
    color: #24344D !important;
    background-color: #FFFFFF !important;
}

/* Statistics */
div[data-testid="stMetric"] {
    background-color: white;
    border: 1px solid #E1E8F0;
    padding: 20px;
    border-radius: 15px;
    box-shadow: 0 3px 12px rgba(20, 50, 80, 0.06);
}

/* Buttons */
div.stButton > button {
    background-color: #246BCE;
    color: white;
    border-radius: 10px;
    border: none;
    padding: 10px 20px;
    font-weight: 600;
}

div.stButton > button:hover {
    background-color: #174F9C;
    color: white;
}

/* Meeting Transcript Label */
.stTextArea label,
.stTextArea label p {
    color: #172B4D !important;
    font-size: 18px !important;
    font-weight: 700 !important;
}

/* Text inside Transcript Box */
.stTextArea textarea {
    color: #172B4D !important;
    background-color: #FFFFFF !important;
    font-size: 17px !important;
    font-weight: 500 !important;
    border: 1px solid #A8BED8 !important;
    border-radius: 12px !important;
}

/* Placeholder text */
.stTextArea textarea::placeholder {
    color: #71839B !important;
    opacity: 1 !important;
}
/* Dashboard Metrics - Strong Colors */

div[data-testid="stMetric"] {
    background-color: #FFFFFF !important;
    border: 1px solid #C5D8F2 !important;
    border-radius: 14px !important;
    padding: 18px !important;
}

div[data-testid="stMetric"] label,
div[data-testid="stMetricLabel"],
div[data-testid="stMetricLabel"] p {
    color: #172B4D !important;
    font-weight: 800 !important;
    opacity: 1 !important;
}

div[data-testid="stMetricValue"],
div[data-testid="stMetricValue"] div,
div[data-testid="stMetricValue"] p {
    color: #1456A0 !important;
    font-size: 32px !important;
    font-weight: 900 !important;
    opacity: 1 !important;
    -webkit-text-fill-color: #1456A0 !important;
}
</style>
""", unsafe_allow_html=True)


client = genai.Client(
    api_key=st.secrets["GEMINI_API_KEY"]
)


def get_deadline_status(deadline):
    if not deadline or deadline.strip().lower() in [
        "not specified", "none", ""
    ]:
        return "Needs Deadline"

    return "Deadline Set"


st.title("🎙️ AI Meeting Intelligence")

st.markdown(
    """
    <p style="color: #8B8FA3; font-size: 18px;">
        Your Smart AI-Powered Meeting Assistant
    </p>
    """,
    unsafe_allow_html=True
)


# 1. Upload Recording
st.header("1. Upload Meeting Recording")

audio = st.file_uploader(
    "Upload your meeting recording",
    type=["mp3", "wav", "m4a"]
)

if "transcript_box" not in st.session_state:
    st.session_state.transcript_box = ""

if audio:
    st.success("Audio uploaded successfully!")
    st.audio(audio)

    if st.button("🎧 Transcribe Audio"):
        temp_path = None

        try:
            with st.spinner("AI is listening..."):
                suffix = os.path.splitext(audio.name)[1]

                with tempfile.NamedTemporaryFile(
                    delete=False, suffix=suffix
                ) as temp_file:
                    temp_file.write(audio.getvalue())
                    temp_path = temp_file.name

                model = whisper.load_model("tiny")
                result = model.transcribe(temp_path)

                st.session_state.transcript_box = result["text"]

            st.success("Transcription completed!")

        except Exception as e:
            st.error(f"Transcription error: {e}")

        finally:
            if temp_path and os.path.exists(temp_path):
                os.remove(temp_path)


# 2. Transcription
st.divider()
st.header("2. Meeting Transcription")

transcript = st.text_area(
    "Meeting Transcript",
    placeholder="Your meeting transcript will appear here...",
    height=200,
    key="transcript_box"
)


# 3. Meeting Insights
st.divider()
st.header("3. AI Meeting Insights")

if st.button("✨ Generate Meeting Insights"):

    meeting_text = st.session_state.transcript_box.strip()

    if not meeting_text:
        st.warning("Please add a meeting transcript first.")

    else:
        try:
            with st.spinner("Gemini is analyzing your meeting..."):

                prompt = f"""
You are an AI meeting assistant.
Analyze the following meeting transcript.

Return ONLY valid JSON with this exact structure:
{{
    "summary": "A clear meeting summary",
    "decisions": ["decision 1", "decision 2"],
    "tasks": [
        {{
            "person": "Responsible person's name",
            "task": "Task description",
            "deadline": "Deadline or Not specified"
        }}
    ]
}}

Important:
- Understand the meaning, not just keywords.
- Do not invent decisions, names, tasks, or deadlines.
- If the person is unknown, write Not specified.
- If no deadline is mentioned, write Not specified.
- Write the results in the same language as the transcript.

Transcript:
{meeting_text}
"""

                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt
                )

                result = json.loads(response.text)

            st.session_state.meeting_result = result

            # Reset task completion when a new meeting is analyzed
            for i in range(len(result.get("tasks", []))):
                st.session_state[f"task_done_{i}"] = False

            st.success("Meeting analysis completed!")

        except json.JSONDecodeError:
            st.error("Gemini returned an unexpected response. Please try again.")

        except Exception as e:
            st.error(f"Analysis error: {e}")


# Display saved meeting results
if "meeting_result" in st.session_state:

    result = st.session_state.meeting_result

    decisions = result.get("decisions", [])
    tasks = result.get("tasks", [])

    # Meeting Summary
    st.subheader("📝 Meeting Summary")

    st.markdown("""
    <div style="
        background-color: white;
        padding: 22px;
        border-radius: 14px;
        border-left: 5px solid #246BCE;
        box-shadow: 0 3px 12px rgba(20, 50, 80, 0.06);
        color: #24344D;
        font-size: 17px;
        line-height: 1.7;
    ">
    """ + result.get("summary", "No summary available.") + """
    </div>
    """, unsafe_allow_html=True)

    # Key Decisions
    st.subheader("🎯 Key Decisions")

    if decisions:
        for i, decision in enumerate(decisions, 1):
            st.markdown(f"""
            <div style="
                background-color: white;
                padding: 15px 20px;
                margin-bottom: 12px;
                border-radius: 12px;
                border-left: 5px solid #3984D6;
                box-shadow: 0 3px 10px rgba(20, 50, 80, 0.05);
                color: #24344D;
                font-size: 16px;
                font-weight: 600;
            ">
                <span style="color: #246BCE;">Decision {i}</span><br>
                {decision}
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info("No decisions detected.")

    # Dashboard Statistics
    completed_tasks = sum(
        st.session_state.get(f"task_done_{i}", False)
        for i in range(len(tasks))
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Decisions", len(decisions))

    with col2:
        st.metric("Total Tasks", len(tasks))

    with col3:
        st.metric("Completed Tasks", completed_tasks)

    st.divider()

    # Task Management
    st.subheader("📌 Action Items & Task Management")

    if tasks:

        task_rows = []

        for i, task in enumerate(tasks):
            task_rows.append({
                "Responsible Person": task.get("person", "Not specified"),
                "Task": task.get("task", ""),
                "Deadline": task.get("deadline", "Not specified"),
                "Deadline Status": get_deadline_status(
                    task.get("deadline", "Not specified")
                ),
                "Completion": (
                    "Completed"
                    if st.session_state.get(f"task_done_{i}", False)
                    else "Pending"
                )
            })

        st.dataframe(
            task_rows,
            use_container_width=True,
            hide_index=True,
            height=250,
            column_config={
                "Responsible Person": st.column_config.TextColumn(
                    "👤 Responsible Person",
                    width="medium"
                ),
                "Task": st.column_config.TextColumn(
                    "📋 Task Description",
                    width="large"
                ),
                "Deadline": st.column_config.TextColumn(
                    "📅 Deadline",
                    width="medium"
                ),
                "Deadline Status": st.column_config.TextColumn(
                    "⏳ Deadline Status",
                    width="medium"
                ),
                "Completion": st.column_config.TextColumn(
                    "✅ Completion",
                    width="medium"
                )
            }
        )

        st.write("**Update Task Progress:**")

        for i, task in enumerate(tasks):
            st.checkbox(
                f"Task {i + 1}: {task.get('task', '')}",
                key=f"task_done_{i}"
            )

    else:
        st.info("No action items detected.")

    # Download Meeting Report
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Meeting Report"

    # Colors
    dark_blue = "1F3864"
    white = "FFFFFF"
    green = "D9EAD3"
    yellow = "FFF2CC"

    # Main Title
    sheet.merge_cells("A1:E1")
    sheet["A1"] = "AI MEETING INTELLIGENCE REPORT"
    sheet["A1"].font = Font(
        bold=True, size=18, color=white
    )
    sheet["A1"].fill = PatternFill(
        "solid", fgColor=dark_blue
    )
    sheet["A1"].alignment = Alignment(
        horizontal="center", vertical="center"
    )
    sheet.row_dimensions[1].height = 35

    # Meeting Summary
    sheet.merge_cells("A3:E3")
    sheet["A3"] = "MEETING SUMMARY"
    sheet["A3"].font = Font(bold=True, color=white, size=12)
    sheet["A3"].fill = PatternFill("solid", fgColor=dark_blue)

    sheet.merge_cells("A4:E5")
    sheet["A4"] = result.get("summary", "")
    sheet["A4"].alignment = Alignment(
        wrap_text=True, vertical="center"
    )
    sheet.row_dimensions[4].height = 35
    sheet.row_dimensions[5].height = 25

    # Key Decisions
    sheet.merge_cells("A7:E7")
    sheet["A7"] = "KEY DECISIONS"
    sheet["A7"].font = Font(bold=True, color=white, size=12)
    sheet["A7"].fill = PatternFill("solid", fgColor=dark_blue)

    row = 8

    for decision in decisions:
        sheet.merge_cells(
            start_row=row, start_column=1,
            end_row=row, end_column=5
        )
        cell = sheet.cell(row=row, column=1, value="• " + decision)
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        row += 1

    # Action Items
    row += 1
    sheet.merge_cells(
        start_row=row, start_column=1,
        end_row=row, end_column=5
    )
    section = sheet.cell(
        row=row, column=1, value="ACTION ITEMS"
    )
    section.font = Font(bold=True, color=white, size=12)
    section.fill = PatternFill("solid", fgColor=dark_blue)

    row += 1

    headers = [
        "Responsible Person",
        "Task",
        "Deadline",
        "Deadline Status",
        "Completion"
    ]

    for col, header in enumerate(headers, 1):
        cell = sheet.cell(row=row, column=col, value=header)
        cell.font = Font(bold=True, color=white)
        cell.fill = PatternFill("solid", fgColor=dark_blue)
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True
        )

    header_row = row
    row += 1

    for i, task in enumerate(tasks):
        values = [
            task.get("person", "Not specified"),
            task.get("task", ""),
            task.get("deadline", "Not specified"),
            get_deadline_status(
                task.get("deadline", "Not specified")
            ),
            "Completed"
            if st.session_state.get(f"task_done_{i}", False)
            else "Pending"
        ]

        for col, value in enumerate(values, 1):
            cell = sheet.cell(row=row, column=col, value=value)
            cell.alignment = Alignment(
                vertical="center",
                wrap_text=True
            )

            if col == 5:
                color = green if value == "Completed" else yellow
                cell.fill = PatternFill("solid", fgColor=color)

        row += 1

    # Column Widths
    widths = {
        "A": 24,
        "B": 45,
        "C": 20,
        "D": 22,
        "E": 18
    }

    for column, width in widths.items():
        sheet.column_dimensions[column].width = width

    # Borders
    thin_border = Border(
        left=Side(style="thin", color="D9E2F3"),
        right=Side(style="thin", color="D9E2F3"),
        top=Side(style="thin", color="D9E2F3"),
        bottom=Side(style="thin", color="D9E2F3")
    )

    for row_cells in sheet.iter_rows():
        for cell in row_cells:
            cell.border = thin_border

    sheet.freeze_panes = f"A{header_row + 1}"

    # Create Excel File
    excel_file = BytesIO()
    workbook.save(excel_file)
    excel_file.seek(0)

    st.download_button(
        label="📥 Download Meeting Report",
        data=excel_file,
        file_name="AI_Meeting_Report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
