from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class UserBase(BaseModel):
    id: str
    username: str
    full_name: str
    role: str

class UserCreate(UserBase):
    password: str

class UserUpdate(BaseModel):
    username: Optional[str] = None
    full_name: Optional[str] = None
    password: Optional[str] = None
    role: Optional[str] = None

class UserResponse(UserBase):
    created_at: datetime
    class Config:
        from_attributes = True

class KelasCreate(BaseModel):
    name: str
    angkatan: str

class KelasResponse(BaseModel):
    id: int
    name: str
    angkatan: str
    created_at: datetime
    class Config:
        from_attributes = True

class MataKuliahCreate(BaseModel):
    kode_mk: str
    name: str
    sks: int = 3
    semester: int = 1

class MataKuliahResponse(BaseModel):
    id: int
    kode_mk: str
    name: str
    sks: int
    semester: int
    created_at: datetime
    class Config:
        from_attributes = True

class PerkuliahanCreate(BaseModel):
    mata_kuliah_id: int
    lecturer_id: str
    kelas_id: int
    semester_aktif: str
    tahun_ajaran: str

class ModuleCreate(BaseModel):
    perkuliahan_id: int
    title: str

class ChapterCreate(BaseModel):
    module_id: int
    order_number: int
    title: str

class SubchapterCreate(BaseModel):
    chapter_id: int
    order_number: int
    title: str
    content_text: Optional[str] = ""

class QuestionSubmit(BaseModel):
    question_id: int
    answer: str

class ReflectionCreate(BaseModel):
    segment_level: str
    segment_ref_id: int
    content: str
