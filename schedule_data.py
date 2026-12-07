
from datetime import date, timedelta

from time_utils import local_today


def create_event(
    event_id,
    title,
    description,
    event_type,
    day_offset,
    start_time,
    end_time,
    location,
    status="scheduled",
    base_date: date | None = None,
):

    event_date = (base_date or date.today()) + timedelta(days=day_offset)

    return {
        "id": event_id,
        "title": title,
        "description": description,
        "event_type": event_type,
        "date": event_date.isoformat(),
        "start_time": start_time,
        "end_time": end_time,
        "location": location,
        "status": status
    }


def create_schedule(timezone_name: str = "UTC"):

    base_date = local_today(timezone_name)

    def create_session_event(*args, **kwargs):
        return create_session_event(*args, base_date=base_date, **kwargs)

    schedule_data = [

        create_session_event(
            "event_001",
            "Project Team Meeting",
            "Discuss progress and divide tasks for the Agentic RAG project.",
            "meeting",
            0,
            "14:00",
            "15:00",
            "Online"
        ),

        create_session_event(
            "event_002",
            "Complete RAG Documentation",
            "Finish documentation for the retrieval pipeline and vector database.",
            "task",
            0,
            "17:00",
            "18:30",
            "Home"
        ),

        create_session_event(
            "event_003",
            "Machine Learning Class",
            "Attend the scheduled machine learning lecture.",
            "class",
            1,
            "10:00",
            "12:00",
            "Room 302"
        ),

        create_session_event(
            "event_004",
            "Doctor Appointment",
            "Routine medical consultation.",
            "appointment",
            1,
            "15:00",
            "16:00",
            "City Clinic"
        ),

        create_session_event(
            "event_005",
            "LangGraph Workshop",
            "Hands-on workshop covering LangGraph agents and tool calling.",
            "workshop",
            3,
            "10:00",
            "13:00",
            "Computer Lab"
        ),

        create_session_event(
            "event_006",
            "Assignment Submission",
            "Submit the Agentic AI course assignment.",
            "deadline",
            3,
            "16:00",
            "16:30",
            "Online"
        ),

        create_session_event(
            "event_007",
            "Project Review Meeting",
            "Review the current implementation with the project team.",
            "meeting",
            5,
            "11:00",
            "12:00",
            "Google Meet"
        ),

        create_session_event(
            "event_008",
            "AI Research Reading",
            "Read and summarize a recent paper related to RAG systems.",
            "task",
            5,
            "16:00",
            "17:30",
            "Home"
        ),

        create_session_event(
            "event_009",
            "Cloud Computing Workshop",
            "Learn deployment concepts and cloud hosting fundamentals.",
            "workshop",
            6,
            "10:00",
            "13:00",
            "Seminar Hall"
        ),

        create_session_event(
            "event_010",
            "Database Lab",
            "Practice database queries and database management concepts.",
            "class",
            8,
            "09:30",
            "11:30",
            "Database Lab"
        ),

        create_session_event(
            "event_011",
            "Team Brainstorming",
            "Brainstorm improvements for the schedule assistant.",
            "meeting",
            8,
            "14:00",
            "15:00",
            "Online"
        ),

        create_session_event(
            "event_012",
            "Dentist Appointment",
            "Scheduled dental check-up.",
            "appointment",
            10,
            "11:00",
            "12:00",
            "Dental Clinic"
        ),

        create_session_event(
            "event_013",
            "Coding Practice",
            "Practice graph and dynamic programming problems.",
            "task",
            10,
            "16:00",
            "18:00",
            "Home"
        ),

        create_session_event(
            "event_014",
            "RAG System Workshop",
            "Advanced workshop covering retrieval strategies and vector databases.",
            "workshop",
            12,
            "10:00",
            "13:00",
            "Innovation Lab"
        ),

        create_session_event(
            "event_015",
            "Project Development",
            "Implement schedule retrieval and agent decision-making.",
            "project",
            14,
            "09:00",
            "12:00",
            "Home"
        ),

        create_session_event(
            "event_016",
            "Faculty Meeting",
            "Discuss project progress and upcoming academic activities.",
            "meeting",
            14,
            "15:00",
            "16:00",
            "Faculty Room"
        ),

        create_session_event(
            "event_017",
            "Software Engineering Class",
            "Attend software engineering lecture.",
            "class",
            16,
            "10:00",
            "12:00",
            "Room 204"
        ),

        create_session_event(
            "event_018",
            "GitHub Project Update",
            "Update README and push the latest project changes.",
            "task",
            16,
            "17:00",
            "18:00",
            "Home"
        ),

        create_session_event(
            "event_019",
            "Career Guidance Session",
            "Attend career and internship guidance session.",
            "appointment",
            18,
            "11:00",
            "12:00",
            "Career Center"
        ),

        create_session_event(
            "event_020",
            "Agent Testing",
            "Test the schedule assistant with different user queries.",
            "project",
            18,
            "15:00",
            "17:00",
            "Computer Lab"
        ),

        create_session_event(
            "event_021",
            "Hackathon Preparation",
            "Prepare presentation and demo for the upcoming hackathon.",
            "task",
            20,
            "10:00",
            "12:30",
            "Home"
        ),

        create_session_event(
            "event_022",
            "Team Meeting",
            "Discuss final project integration and deployment.",
            "meeting",
            21,
            "14:00",
            "15:00",
            "Google Meet"
        ),

        create_session_event(
            "event_023",
            "AI Seminar",
            "Attend seminar on modern generative AI systems.",
            "seminar",
            23,
            "10:00",
            "12:00",
            "Auditorium"
        ),

        create_session_event(
            "event_024",
            "Project Documentation",
            "Prepare technical documentation for deployment.",
            "task",
            23,
            "16:00",
            "18:00",
            "Home"
        ),

        create_session_event(
            "event_025",
            "Cloud Deployment Practice",
            "Practice deploying FastAPI applications on Render.",
            "workshop",
            25,
            "11:00",
            "13:00",
            "Computer Lab"
        ),

        create_session_event(
            "event_026",
            "Project Demo",
            "Demonstrate the completed Agentic RAG schedule assistant.",
            "meeting",
            26,
            "15:00",
            "16:00",
            "Seminar Hall"
        ),

        create_session_event(
            "event_027",
            "Resume Update",
            "Add the Agentic RAG project to the technical projects section.",
            "task",
            27,
            "17:00",
            "18:00",
            "Home"
        ),

        create_session_event(
            "event_028",
            "Technical Interview Practice",
            "Practice Python, machine learning, and system design questions.",
            "task",
            28,
            "10:00",
            "12:00",
            "Home"
        ),

        create_session_event(
            "event_029",
            "Final Project Review",
            "Review the complete project before final submission.",
            "meeting",
            29,
            "14:00",
            "15:00",
            "Online"
        ),

        create_session_event(
            "event_030",
            "Project Submission",
            "Submit the final deployed URL for the Agentic RAG Schedule Assistant.",
            "deadline",
            30,
            "17:00",
            "17:30",
            "Course Portal"
        )
    ]

    return schedule_data
