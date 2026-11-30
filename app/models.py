from datetime import datetime
from typing import Optional, List
import json
from sqlalchemy import String, Integer, Float, Boolean, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base

class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(50), primary_key=True) # NIM / NIDN / username
    username: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False) # 'admin', 'dosen', 'mahasiswa'
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    tahun_masuk: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    semester_aktif: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    kelas_memberships: Mapped[List["MahasiswaKelas"]] = relationship(back_populates="mahasiswa", foreign_keys="[MahasiswaKelas.mahasiswa_id]", cascade="all, delete-orphan")
    perkuliahan_assigned: Mapped[List["Perkuliahan"]] = relationship(back_populates="lecturer", foreign_keys="[Perkuliahan.lecturer_id]", cascade="all, delete-orphan", lazy="selectin")
    quiz_attempts: Mapped[List["QuizAttempt"]] = relationship(back_populates="student", cascade="all, delete-orphan")
    test_attempts: Mapped[List["TestAttempt"]] = relationship(back_populates="student", cascade="all, delete-orphan")
    schedules: Mapped[List["Schedule"]] = relationship(back_populates="student", cascade="all, delete-orphan")
    reflections: Mapped[List["Reflection"]] = relationship(back_populates="student", cascade="all, delete-orphan")
    pengumpulan_tugas: Mapped[List["PengumpulanTugas"]] = relationship(back_populates="mahasiswa", cascade="all, delete-orphan")

class Kelas(Base):
    __tablename__ = "kelas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    angkatan: Mapped[str] = mapped_column(String(20), nullable=False)
    created_by: Mapped[Optional[str]] = mapped_column(String(50), ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    mahasiswa_members: Mapped[List["MahasiswaKelas"]] = relationship(back_populates="kelas", cascade="all, delete-orphan")
    perkuliahans: Mapped[List["Perkuliahan"]] = relationship(back_populates="kelas", cascade="all, delete-orphan")

class MahasiswaKelas(Base):
    __tablename__ = "mahasiswa_kelas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mahasiswa_id: Mapped[str] = mapped_column(String(50), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    kelas_id: Mapped[int] = mapped_column(Integer, ForeignKey("kelas.id", ondelete="CASCADE"), nullable=False)
    tahun_ajaran: Mapped[str] = mapped_column(String(20), nullable=False)

    mahasiswa: Mapped["User"] = relationship(back_populates="kelas_memberships")
    kelas: Mapped["Kelas"] = relationship(back_populates="mahasiswa_members")

class MataKuliah(Base):
    __tablename__ = "mata_kuliah"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    kode_mk: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    sks: Mapped[int] = mapped_column(Integer, default=3)
    semester: Mapped[int] = mapped_column(Integer, default=1)
    created_by: Mapped[Optional[str]] = mapped_column(String(50), ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    perkuliahans: Mapped[List["Perkuliahan"]] = relationship(back_populates="mata_kuliah", cascade="all, delete-orphan")

class Perkuliahan(Base):
    __tablename__ = "perkuliahan"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mata_kuliah_id: Mapped[int] = mapped_column(Integer, ForeignKey("mata_kuliah.id", ondelete="CASCADE"), nullable=False)
    lecturer_id: Mapped[str] = mapped_column(String(50), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    kelas_id: Mapped[int] = mapped_column(Integer, ForeignKey("kelas.id", ondelete="CASCADE"), nullable=False)
    semester_aktif: Mapped[str] = mapped_column(String(20), nullable=False) # e.g. "Ganjil" / "Genap"
    tahun_ajaran: Mapped[str] = mapped_column(String(20), nullable=False)   # e.g. "2025/2026"
    hari: Mapped[Optional[str]] = mapped_column(String(20), nullable=True) # e.g. "Senin", "Selasa", dll.
    jam_mulai: Mapped[Optional[str]] = mapped_column(String(10), nullable=True) # e.g. "08:00"
    jam_selesai: Mapped[Optional[str]] = mapped_column(String(10), nullable=True) # e.g. "10:00"
    assigned_by: Mapped[Optional[str]] = mapped_column(String(50), ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    mata_kuliah: Mapped["MataKuliah"] = relationship(back_populates="perkuliahans", lazy="selectin")
    lecturer: Mapped["User"] = relationship(back_populates="perkuliahan_assigned", foreign_keys=[lecturer_id])
    kelas: Mapped["Kelas"] = relationship(back_populates="perkuliahans")
    modules: Mapped[List["Module"]] = relationship(back_populates="perkuliahan", cascade="all, delete-orphan")
    tugas_list: Mapped[List["Tugas"]] = relationship(back_populates="perkuliahan", cascade="all, delete-orphan")

class Module(Base):
    __tablename__ = "modules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    perkuliahan_id: Mapped[int] = mapped_column(Integer, ForeignKey("perkuliahan.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    quiz_duration_minutes: Mapped[Optional[int]] = mapped_column(Integer, default=60)
    is_finalized: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    perkuliahan: Mapped["Perkuliahan"] = relationship(back_populates="modules")
    chapters: Mapped[List["Chapter"]] = relationship(back_populates="module", cascade="all, delete-orphan", order_by="Chapter.order_number")
    questions: Mapped[List["Question"]] = relationship(back_populates="module", cascade="all, delete-orphan")

class Chapter(Base):
    __tablename__ = "chapters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    module_id: Mapped[int] = mapped_column(Integer, ForeignKey("modules.id", ondelete="CASCADE"), nullable=False)
    order_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    quiz_duration_minutes: Mapped[Optional[int]] = mapped_column(Integer, default=30)
    is_finalized: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    module: Mapped["Module"] = relationship(back_populates="chapters")
    subchapters: Mapped[List["Subchapter"]] = relationship(back_populates="chapter", cascade="all, delete-orphan", order_by="Subchapter.order_number")
    questions: Mapped[List["Question"]] = relationship(back_populates="chapter", cascade="all, delete-orphan")

class Subchapter(Base):
    __tablename__ = "subchapters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    chapter_id: Mapped[int] = mapped_column(Integer, ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False)
    order_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    content_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    quiz_duration_minutes: Mapped[Optional[int]] = mapped_column(Integer, default=15)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    chapter: Mapped["Chapter"] = relationship(back_populates="subchapters")
    questions: Mapped[List["Question"]] = relationship(back_populates="subchapter", cascade="all, delete-orphan")

class Question(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    segment_level: Mapped[str] = mapped_column(String(20), nullable=False) # 'subchapter', 'chapter', 'module'
    subchapter_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("subchapters.id", ondelete="CASCADE"), nullable=True)
    chapter_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("chapters.id", ondelete="CASCADE"), nullable=True)
    module_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("modules.id", ondelete="CASCADE"), nullable=True)
    question_type: Mapped[str] = mapped_column(String(20), nullable=False) # 'pg', 'essay'
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[Optional[str]] = mapped_column(Text, nullable=True) # JSON array string for PG options
    correct_option: Mapped[Optional[str]] = mapped_column(String(10), nullable=True) # e.g., 'A', 'B', 'C', 'D' or index
    answer_key: Mapped[Optional[str]] = mapped_column(Text, nullable=True) # for essay
    answer_embedding: Mapped[Optional[str]] = mapped_column(Text, nullable=True) # JSON list vector string for IndoBERT embedding
    is_validated: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    subchapter: Mapped[Optional["Subchapter"]] = relationship(back_populates="questions")
    chapter: Mapped[Optional["Chapter"]] = relationship(back_populates="questions")
    module: Mapped[Optional["Module"]] = relationship(back_populates="questions")
    attempts: Mapped[List["QuizAttempt"]] = relationship(back_populates="question", cascade="all, delete-orphan")

class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[str] = mapped_column(String(50), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    question_id: Mapped[int] = mapped_column(Integer, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False)
    student_answer: Mapped[str] = mapped_column(Text, nullable=False)
    similarity_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    student: Mapped["User"] = relationship(back_populates="quiz_attempts")
    question: Mapped["Question"] = relationship(back_populates="attempts")

class TestAttempt(Base):
    __tablename__ = "test_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[str] = mapped_column(String(50), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    segment_level: Mapped[str] = mapped_column(String(20), nullable=False) # 'subchapter', 'chapter', 'module', 'pretest'
    segment_ref_id: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(250), nullable=False)
    course_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    score_percentage: Mapped[float] = mapped_column(Float, nullable=False)
    is_passed: Mapped[bool] = mapped_column(Boolean, default=False)
    correct_count: Mapped[int] = mapped_column(Integer, default=0)
    total_questions: Mapped[int] = mapped_column(Integer, default=0)
    details_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    student: Mapped["User"] = relationship(back_populates="test_attempts")

class Schedule(Base):
    __tablename__ = "schedules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[str] = mapped_column(String(50), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    segment_level: Mapped[str] = mapped_column(String(20), nullable=False) # 'subchapter', 'chapter', 'module'
    segment_ref_id: Mapped[int] = mapped_column(Integer, nullable=False) # FK to subchapter/chapter/module ID
    easiness_factor: Mapped[float] = mapped_column(Float, default=2.5)
    interval: Mapped[int] = mapped_column(Integer, default=1) # days
    repetition_count: Mapped[int] = mapped_column(Integer, default=0)
    next_review: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    is_passed: Mapped[bool] = mapped_column(Boolean, default=False)

    student: Mapped["User"] = relationship(back_populates="schedules")

class Reflection(Base):
    __tablename__ = "reflections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[str] = mapped_column(String(50), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    segment_level: Mapped[str] = mapped_column(String(20), nullable=False)
    segment_ref_id: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_initial_priming: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    student: Mapped["User"] = relationship(back_populates="reflections")

class Tugas(Base):
    __tablename__ = "tugas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    perkuliahan_id: Mapped[int] = mapped_column(Integer, ForeignKey("perkuliahan.id", ondelete="CASCADE"), nullable=False)
    judul: Mapped[str] = mapped_column(String(200), nullable=False)
    deskripsi: Mapped[str] = mapped_column(Text, nullable=False)
    segment_level: Mapped[Optional[str]] = mapped_column(String(20), nullable=True) # 'subchapter', 'chapter', 'module'
    segment_ref_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    deadline: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    is_in_class: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    perkuliahan: Mapped["Perkuliahan"] = relationship(back_populates="tugas_list")
    pengumpulan_list: Mapped[List["PengumpulanTugas"]] = relationship(back_populates="tugas", cascade="all, delete-orphan")

class PengumpulanTugas(Base):
    __tablename__ = "pengumpulan_tugas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tugas_id: Mapped[int] = mapped_column(Integer, ForeignKey("tugas.id", ondelete="CASCADE"), nullable=False)
    mahasiswa_id: Mapped[str] = mapped_column(String(50), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    waktu_kumpul: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    nilai: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    feedback: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    tugas: Mapped["Tugas"] = relationship(back_populates="pengumpulan_list")
    mahasiswa: Mapped["User"] = relationship(back_populates="pengumpulan_tugas")
