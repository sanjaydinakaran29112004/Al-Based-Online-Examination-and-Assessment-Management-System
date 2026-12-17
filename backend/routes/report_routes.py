import csv
import io
from flask import Blueprint, Response, request
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
import openpyxl
from config import BrandingConfig
from database import get_db
from middleware.auth import auth_required, role_required, get_current_user
from utils.helpers import api_error, to_object_id, sanitize_spreadsheet_cell, utc_now

report_bp = Blueprint("reports", __name__, url_prefix="/api/v1/reports")


@report_bp.route("/results/<result_id>/pdf", methods=["GET"])
@auth_required
def download_result_pdf(result_id):
    db = get_db()
    user = get_current_user()
    rid = to_object_id(result_id)
    res = db.results.find_one({"_id": rid}) if rid else None
    if not res:
        return api_error("Result not found.", 404)

    if user["role"] == "student":
        if str(res["studentId"]) != str(user["_id"]):
            return api_error("Access denied.", 403)
        if res.get("status") not in ("Published", "Revised"):
            return api_error("Result is not published yet.", 403)

    exam = db.examinations.find_one({"_id": res["examinationId"]}) or {}
    student = db.users.find_one({"_id": res["studentId"]}) or {}
    stu_profile = db.students.find_one({"userId": res["studentId"]}) or {}

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph(BrandingConfig.FULL_PRODUCT_NAME, styles["Title"]),
        Paragraph(BrandingConfig.ACADEMIC_TITLE, styles["Normal"]),
        Spacer(1, 12),
        Paragraph("Official Examination Scorecard", styles["Heading2"]),
        Spacer(1, 8),
    ]

    info_data = [
        ["Student Name", student.get("fullName", "N/A"), "Registration No", stu_profile.get("registrationNumber", "N/A")],
        ["Examination", exam.get("title", "N/A"), "Exam Code", exam.get("code", "N/A")],
        ["Obtained Marks", f"{res.get('obtainedMarks', 0)} / {res.get('totalMarks', 0)}", "Percentage", f"{res.get('percentage', 0)}%"],
        ["Grade", res.get("grade", "N/A"), "Status", res.get("passStatus", "N/A")],
        ["Generated On (UTC)", utc_now().strftime("%Y-%m-%d %H:%M UTC"), "Result Status", res.get("status", "")],
    ]
    t = Table(info_data, colWidths=[110, 160, 100, 140])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
        ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#F1F5F9")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(t)
    elements.append(Spacer(1, 16))

    topics = res.get("topicBreakdown") or []
    if topics:
        elements.append(Paragraph("Topic-wise Performance Breakdown", styles["Heading3"]))
        t_rows = [["Topic", "Obtained Marks", "Total Marks"]]
        for tb in topics:
            t_rows.append([tb.get("topic", ""), str(tb.get("obtainedMarks", 0)), str(tb.get("totalMarks", 0))])
        tt = Table(t_rows, colWidths=[260, 125, 125])
        tt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("PADDING", (0, 0), (-1, -1), 6),
        ]))
        elements.append(tt)

    doc.build(elements)
    buffer.seek(0)
    return Response(
        buffer.getvalue(),
        mimetype="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=scorecard_{result_id}.pdf"},
    )


@report_bp.route("/examinations/<exam_id>/excel", methods=["GET"])
@role_required("admin", "faculty")
def download_exam_excel(exam_id):
    db = get_db()
    eid = to_object_id(exam_id)
    exam = db.examinations.find_one({"_id": eid}) if eid else None
    if not exam:
        return api_error("Examination not found.", 404)

    results = list(db.results.find({"examinationId": eid}).sort("obtainedMarks", -1))
    stu_ids = [r["studentId"] for r in results]
    users_map = {u["_id"]: u for u in db.users.find({"_id": {"$in": stu_ids}})}
    stu_map = {s["userId"]: s for s in db.students.find({"userId": {"$in": stu_ids}})}

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Exam Results"
    ws.append([BrandingConfig.FULL_PRODUCT_NAME, f"Examination: {exam['title']} ({exam['code']})"])
    ws.append(["Generated At", utc_now().strftime("%Y-%m-%d %H:%M UTC")])
    ws.append([])
    ws.append(["Student Name", "Email", "Registration No", "Obtained Marks", "Total Marks", "Percentage", "Grade", "Pass Status", "Result Status"])

    for r in results:
        u = users_map.get(r["studentId"], {})
        sp = stu_map.get(r["studentId"], {})
        ws.append([
            sanitize_spreadsheet_cell(u.get("fullName", "")),
            sanitize_spreadsheet_cell(u.get("email", "")),
            sanitize_spreadsheet_cell(sp.get("registrationNumber", "")),
            r.get("obtainedMarks", 0),
            r.get("totalMarks", 0),
            r.get("percentage", 0),
            sanitize_spreadsheet_cell(r.get("grade", "")),
            sanitize_spreadsheet_cell(r.get("passStatus", "")),
            sanitize_spreadsheet_cell(r.get("status", "")),
        ])

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return Response(
        buf.getvalue(),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=exam_{exam['code']}_results.xlsx"},
    )


@report_bp.route("/student/performance", methods=["GET"])
@role_required("student")
def download_student_performance_csv():
    db = get_db()
    user = get_current_user()
    sid = to_object_id(user["_id"])
    results = list(db.results.find({"studentId": sid, "status": {"$in": ["Published", "Revised"]}}))
    exam_ids = [r["examinationId"] for r in results]
    exams = {e["_id"]: e for e in db.examinations.find({"_id": {"$in": exam_ids}})}

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["Examination", "Code", "Obtained Marks", "Total Marks", "Percentage", "Grade", "Pass Status"])
    for r in results:
        ex = exams.get(r["examinationId"], {})
        writer.writerow([
            sanitize_spreadsheet_cell(ex.get("title", "")),
            sanitize_spreadsheet_cell(ex.get("code", "")),
            r.get("obtainedMarks", 0),
            r.get("totalMarks", 0),
            r.get("percentage", 0),
            sanitize_spreadsheet_cell(r.get("grade", "")),
            sanitize_spreadsheet_cell(r.get("passStatus", "")),
        ])
    return Response(
        out.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=student_performance_report.csv"},
    )


@report_bp.route("/admin/export", methods=["GET"])
@role_required("admin")
def download_admin_export():
    db = get_db()
    report_type = request.args.get("type", "examinations")
    out = io.StringIO()
    writer = csv.writer(out)

    if report_type == "students":
        writer.writerow(["Full Name", "Email", "Registration No", "Status"])
        stu_map = {s["userId"]: s for s in db.students.find({})}
        for u in db.users.find({"role": "student"}):
            sp = stu_map.get(u["_id"], {})
            writer.writerow([
                sanitize_spreadsheet_cell(u.get("fullName", "")),
                sanitize_spreadsheet_cell(u.get("email", "")),
                sanitize_spreadsheet_cell(sp.get("registrationNumber", "")),
                "Active" if u.get("isActive", True) else "Inactive",
            ])
    else:
        writer.writerow(["Title", "Code", "Type", "Duration", "Total Marks", "Status"])
        for e in db.examinations.find({}):
            writer.writerow([
                sanitize_spreadsheet_cell(e.get("title", "")),
                sanitize_spreadsheet_cell(e.get("code", "")),
                sanitize_spreadsheet_cell(e.get("examinationType", "")),
                e.get("duration", 0),
                e.get("totalMarks", 0),
                sanitize_spreadsheet_cell(e.get("status", "")),
            ])

    return Response(
        out.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=admin_{report_type}_report.csv"},
    )
