import io
import secrets
from typing import List, Tuple

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, joinedload

from app.core.errors import AppError
from app.core.security import utcnow
from app.models import Prediction, Report, User
from app.schemas.prediction import ReportOut
from app.services.audit_service import log_audit
from app.services.subscription_service import SubscriptionService


def _fmt_mad(val: float) -> str:
    return f"{val:,.0f} MAD".replace(",", " ")


class ReportService:
    @staticmethod
    def list_user_reports(db: Session, user: User) -> List[ReportOut]:
        rows = db.scalars(
            select(Report)
            .where(Report.user_id == user.id)
            .order_by(desc(Report.created_at))
        ).all()
        return [
            ReportOut(
                id=r.id,
                prediction_id=r.prediction_id,
                report_number=r.report_number,
                title=r.title,
                file_size_bytes=r.file_size_bytes,
                created_at=r.created_at,
            )
            for r in rows
        ]

    @staticmethod
    def build_pdf_bytes(pred: Prediction, owner: User, report_number: str) -> bytes:
        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=A4,
            leftMargin=1.8 * cm,
            rightMargin=1.8 * cm,
            topMargin=1.8 * cm,
            bottomMargin=1.8 * cm,
            title=f"ImmoPredict Maroc Valuation Report {report_number}",
        )
        styles = getSampleStyleSheet()
        navy = colors.HexColor("#0F172A")
        blue = colors.HexColor("#2563EB")
        slate = colors.HexColor("#64748B")
        light_bg = colors.HexColor("#F8FAFC")
        border = colors.HexColor("#E2E8F0")
        emerald = colors.HexColor("#059669")

        title_style = ParagraphStyle(
            "ImmoTitle", parent=styles["Heading1"], fontSize=20, textColor=navy, spaceAfter=4
        )
        subtitle_style = ParagraphStyle(
            "ImmoSub", parent=styles["Normal"], fontSize=10, textColor=slate, spaceAfter=14
        )
        section_style = ParagraphStyle(
            "ImmoSection", parent=styles["Heading2"], fontSize=12, textColor=blue, spaceBefore=12, spaceAfter=6
        )
        body_style = ParagraphStyle(
            "ImmoBody", parent=styles["Normal"], fontSize=9.5, textColor=navy, leading=14
        )
        disclaimer_style = ParagraphStyle(
            "ImmoDisclaimer", parent=styles["Normal"], fontSize=8.2, textColor=slate, leading=12
        )

        elements = []
        elements.append(Paragraph("ImmoPredict Maroc — AI Valuation Report", title_style))
        elements.append(
            Paragraph(
                f"Report No: <b>{report_number}</b> &nbsp;|&nbsp; Estimation Ref: <b>{pred.reference_code}</b> "
                f"&nbsp;|&nbsp; Date: {pred.created_at.strftime('%Y-%m-%d %H:%M UTC')}",
                subtitle_style,
            )
        )

        # Summary Valuation Box
        est_price = float(pred.estimated_price_mad)
        ppm2 = float(pred.price_per_m2_mad)
        low = float(pred.indicative_range_low_mad)
        high = float(pred.indicative_range_high_mad)

        val_table = Table(
            [
                ["Estimated Property Value", _fmt_mad(est_price)],
                ["Estimated Price / m²", _fmt_mad(ppm2) + " / m²"],
                ["Indicative Range (±10%, heuristic)", f"{_fmt_mad(low)} – {_fmt_mad(high)}"],
                ["Indicative Property Score (heuristic)", f"{pred.indicative_score} / 100"],
                ["Model Version", pred.model_version],
            ],
            colWidths=[7.5 * cm, 9.5 * cm],
        )
        val_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), light_bg),
                    ("TEXTCOLOR", (0, 0), (-1, -1), navy),
                    ("TEXTCOLOR", (1, 0), (1, 0), emerald),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 10),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("GRID", (0, 0), (-1, -1), 0.5, border),
                ]
            )
        )
        elements.append(val_table)

        elements.append(Paragraph("Property Characteristics", section_style))
        prop_table = Table(
            [
                ["City", pred.ville, "Neighborhood", pred.quartier],
                ["Property Type", pred.type_bien, "Standing", pred.standing],
                ["Surface Area", f"{pred.superficie} m²", "Bedrooms / Bathrooms", f"{pred.nb_chambres} / {pred.nb_salles_bain}"],
                ["Floor", str(pred.etage), "Amenities", ", ".join([x for x, b in [("Parking", pred.parking), ("Elevator", pred.ascenseur), ("Terrace", pred.terrasse)] if b]) or "None"],
                ["Reference Period", f"{pred.annee}-{pred.mois:02d}", "Prepared For", owner.full_name],
            ],
            colWidths=[3.8 * cm, 4.7 * cm, 4.0 * cm, 4.5 * cm],
        )
        prop_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), light_bg),
                    ("BACKGROUND", (2, 0), (2, -1), light_bg),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9.2),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("GRID", (0, 0), (-1, -1), 0.5, border),
                ]
            )
        )
        elements.append(prop_table)

        comp = pred.comparable_stats_json or {}
        if comp.get("comparable_count", 0) > 0:
            elements.append(Paragraph("Historical Listing Market Comparison", section_style))
            comp_table = Table(
                [
                    ["Comparison Scope", str(comp.get("scope", "")).replace("_", " ").title()],
                    ["Comparable Listings Found", str(comp.get("comparable_count", 0))],
                    ["Median Listing Price", _fmt_mad(float(comp.get("median_price_mad", 0)))],
                    ["Median Listing Price / m²", _fmt_mad(float(comp.get("median_price_per_m2_mad", 0))) + " / m²"],
                    ["Estimated Price / m² Percentile", f"{comp.get('price_per_m2_percentile', 0)}th percentile"],
                ],
                colWidths=[7.5 * cm, 9.5 * cm],
            )
            comp_table.setStyle(
                TableStyle(
                    [
                        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 9.2),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                        ("TOPPADDING", (0, 0), (-1, -1), 6),
                        ("GRID", (0, 0), (-1, -1), 0.5, border),
                    ]
                )
            )
            elements.append(comp_table)

        elements.append(Spacer(1, 14))
        elements.append(Paragraph("Methodology & Legal Disclaimer", section_style))
        elements.append(
            Paragraph(
                "This valuation was computed by the ImmoPredict Maroc CatBoost machine learning model trained on "
                "36,973 historical Moroccan real estate listings (2020-2026). Market comparison figures reflect "
                "advertised listing prices rather than notarized transaction deeds. The ±10% range and 0-100 quality "
                "score are indicative heuristics rather than statistically validated confidence intervals or bank appraisals.",
                disclaimer_style,
            )
        )
        elements.append(Spacer(1, 8))
        elements.append(Paragraph("ImmoPredict Maroc · AI-Powered Real Estate Intelligence Platform", body_style))

        doc.build(elements)
        return buf.getvalue()

    @staticmethod
    def generate_and_record_pdf(db: Session, user: User, prediction_id: str) -> Tuple[Report, bytes]:
        _, effective_plan, _ = SubscriptionService.get_effective_subscription(db, user.id)
        is_admin = user.role and user.role.name == "ADMIN"
        pdf_allowed = bool((effective_plan.features_json or {}).get("pdf_export", False))
        if not is_admin and not pdf_allowed:
            raise AppError(
                "PDF valuation reports require a Pro or Business subscription.",
                status_code=403,
                code="feature_requires_upgrade",
                details={"feature": "pdf_export", "current_plan": effective_plan.code},
            )

        pred = db.scalar(
            select(Prediction)
            .options(joinedload(Prediction.saved_entry))
            .where(Prediction.id == prediction_id, Prediction.user_id == user.id)
        )
        if not pred:
            raise AppError("Estimation not found.", status_code=404, code="prediction_not_found")

        report_number = f"RPT-{utcnow().strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"
        pdf_bytes = ReportService.build_pdf_bytes(pred, user, report_number)

        report = Report(
            user_id=user.id,
            prediction_id=pred.id,
            report_number=report_number,
            title=f"{pred.type_bien} - {pred.ville} ({pred.quartier})",
            file_size_bytes=len(pdf_bytes),
        )
        db.add(report)
        log_audit(
            db,
            actor_user_id=user.id,
            action="report.generated",
            resource_type="report",
            resource_id=report.id,
            metadata={"report_number": report_number, "prediction_id": pred.id},
        )
        db.commit()
        db.refresh(report)
        return report, pdf_bytes
