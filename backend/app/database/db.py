"""Persistence. Only the URL string and results are stored, never uploaded images."""
import json
from datetime import datetime, timezone

from sqlalchemy import Float, Integer, String, Text, create_engine, func, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


class Prediction(Base):
    __tablename__ = "predictions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[str] = mapped_column(String(40), default=lambda: datetime.now(timezone.utc).isoformat())
    mode: Mapped[str] = mapped_column(String(12))
    url: Mapped[str | None] = mapped_column(Text, nullable=True)
    label: Mapped[str] = mapped_column(String(12))
    probability_phishing: Mapped[float] = mapped_column(Float)
    confidence: Mapped[float] = mapped_column(Float)
    inference_ms: Mapped[float] = mapped_column(Float)
    details: Mapped[str] = mapped_column(Text)
    feedback: Mapped[str | None] = mapped_column(String(10), nullable=True)

    def as_dict(self, full=False):
        d = {k: getattr(self, k) for k in ("id", "created_at", "mode", "url", "label", "probability_phishing",
                                            "confidence", "inference_ms", "feedback")}
        if full:
            d["details"] = json.loads(self.details)
        return d


class Repository:
    def __init__(self, url: str):
        args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        self.engine = create_engine(url, connect_args=args)
        Base.metadata.create_all(self.engine)
        self.session = sessionmaker(self.engine, expire_on_commit=False)

    def add(self, mode, url, result):
        # Heatmap images are not persisted: they can reveal the uploaded screenshot.
        keep = {k: v for k, v in result.items() if k != "gradcam"}
        row = Prediction(mode=mode, url=url, label=result["label"], confidence=result["confidence"],
                         probability_phishing=result["probabilities"]["phishing"],
                         inference_ms=result["inference_ms"], details=json.dumps(keep))
        with self.session() as s:
            s.add(row)
            s.commit()
        return row

    def _filtered(self, q, label, mode, search):
        if label:
            q = q.where(Prediction.label == label)
        if mode:
            q = q.where(Prediction.mode == mode)
        if search:
            q = q.where(Prediction.url.contains(search, autoescape=True))
        return q

    def list(self, label=None, mode=None, search=None, limit=50, offset=0):
        with self.session() as s:
            total = s.scalar(self._filtered(select(func.count(Prediction.id)), label, mode, search))
            q = self._filtered(select(Prediction), label, mode, search)
            rows = s.scalars(q.order_by(Prediction.id.desc()).limit(limit).offset(offset)).all()
        return total, [r.as_dict() for r in rows]

    def get(self, pid):
        with self.session() as s:
            return s.get(Prediction, pid)

    def delete(self, pid):
        with self.session() as s:
            row = s.get(Prediction, pid)
            if row:
                s.delete(row)
                s.commit()
            return bool(row)

    def set_feedback(self, pid, value):
        with self.session() as s:
            row = s.get(Prediction, pid)
            if row:
                row.feedback = value
                s.commit()
            return bool(row)

    def statistics(self):
        with self.session() as s:
            def group(col):
                return {k: v for k, v in s.execute(select(col, func.count()).group_by(col)).all() if k}
            return {"total": s.scalar(select(func.count(Prediction.id))), "by_label": group(Prediction.label),
                    "by_mode": group(Prediction.mode), "feedback": group(Prediction.feedback),
                    "mean_inference_ms": s.scalar(select(func.avg(Prediction.inference_ms)))}
