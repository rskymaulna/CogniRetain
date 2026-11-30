from sqlalchemy import select, func
from app.database import async_session_factory, init_db
from app.models import (
    User, Kelas, MahasiswaKelas, MataKuliah, Perkuliahan,
    Module, Chapter, Subchapter, Question, Schedule
)
from app.auth import get_password_hash

async def seed_data():
    await init_db()
    async with async_session_factory() as session:
        # Jika database sudah terisi (misal setelah pengguna menghapus/menambah user),
        # jangan re-create data seed default secara otomatis saat server hot-reload.
        user_count = (await session.execute(select(func.count(User.id)))).scalar() or 0
        if user_count > 0:
            return
        # 1. Admin Account
        admin = (await session.execute(select(User).where((User.id == "ADM01") | (User.username == "admin")))).scalar_one_or_none()
        if not admin:
            admin = User(
                id="ADM01",
                username="admin",
                full_name="Administrator CogniRetain",
                password=get_password_hash("admin123"),
                role="admin"
            )
            session.add(admin)
        else:
            admin.password = get_password_hash("admin123")

        # 2. Dosen Account
        dosen = (await session.execute(select(User).where((User.id == "DSN01") | (User.username == "dosen")))).scalar_one_or_none()
        if not dosen:
            dosen = User(
                id="DSN01",
                username="dosen",
                full_name="Dr. Eng. Dosen Basis Data, M.T.",
                password=get_password_hash("dosen123"),
                role="dosen"
            )
            session.add(dosen)
        else:
            dosen.password = get_password_hash("dosen123")

        # 3. Mahasiswa Account
        mhs = (await session.execute(select(User).where((User.id == "MHS01") | (User.username == "mhs")))).scalar_one_or_none()
        if not mhs:
            mhs = User(
                id="MHS01",
                username="mhs",
                full_name="Budi Santoso",
                password=get_password_hash("mhs12345"),
                role="mahasiswa"
            )
            session.add(mhs)
        else:
            mhs.password = get_password_hash("mhs12345")

        await session.commit()

        # 4. Master Data Kelas & Mata Kuliah
        kelas = (await session.execute(select(Kelas).where(Kelas.name == "MI-3A"))).scalar_one_or_none()
        if not kelas:
            kelas = Kelas(name="MI-3A", angkatan="2024", created_by=admin.id)
            session.add(kelas)
            await session.commit()

        mk = (await session.execute(select(MataKuliah).where(MataKuliah.kode_mk == "MI-301"))).scalar_one_or_none()
        if not mk:
            mk = MataKuliah(kode_mk="MI-301", name="Perancangan Basis Data", sks=3, semester=3, created_by=admin.id)
            session.add(mk)
            await session.commit()

        # 5. Mahasiswa-Kelas Enrollment
        mk_link = (await session.execute(select(MahasiswaKelas).where(
            MahasiswaKelas.mahasiswa_id == mhs.id,
            MahasiswaKelas.kelas_id == kelas.id
        ))).scalar_one_or_none()
        if not mk_link:
            mk_link = MahasiswaKelas(mahasiswa_id=mhs.id, kelas_id=kelas.id, tahun_ajaran="2025/2026")
            session.add(mk_link)

        # 6. Perkuliahan Assignment
        perkuliahan = (await session.execute(select(Perkuliahan).where(
            Perkuliahan.mata_kuliah_id == mk.id,
            Perkuliahan.lecturer_id == dosen.id,
            Perkuliahan.kelas_id == kelas.id
        ))).scalar_one_or_none()
        if not perkuliahan:
            perkuliahan = Perkuliahan(
                mata_kuliah_id=mk.id,
                lecturer_id=dosen.id,
                kelas_id=kelas.id,
                semester_aktif="Ganjil",
                tahun_ajaran="2025/2026",
                assigned_by=admin.id
            )
            session.add(perkuliahan)
            await session.commit()

        # 7. Sample Module, Chapter & Subchapter
        mod = (await session.execute(select(Module).where(Module.perkuliahan_id == perkuliahan.id))).scalar_one_or_none()
        if not mod:
            mod = Module(
                perkuliahan_id=perkuliahan.id,
                title="Modul 1: Konsep Dasar & Normalisasi Basis Data",
                content_text="Basis data relasional adalah kumpulan data terstruktur yang dikelola oleh Sistem Manajemen Basis Data (DBMS). Normalisasi adalah teknik perancangan basis data untuk mengurangi redundansi data dan mencegah anomali pembaharuan.",
                is_finalized=True
            )
            session.add(mod)
            await session.commit()

            chap1 = Chapter(
                module_id=mod.id,
                order_number=1,
                title="Bab 1: Pengenalan Basis Data Relasional",
                content_text="Pengenalan basis data relasional mencakup entitas, atribut, primary key, dan foreign key.",
                is_finalized=True
            )
            session.add(chap1)
            await session.commit()

            sub1 = Subchapter(
                chapter_id=chap1.id,
                order_number=1,
                title="1.1 Konsep Entitas & Relasi Data",
                content_text="""
Entitas adalah objek di dunia nyata yang dapat dibedakan dari objek lainnya, seperti Mahasiswa, Dosen, atau Mata Kuliah.
Atribut adalah karakteristik atau sifat yang melekat pada suatu entitas, misalnya NIM dan Nama Mahasiswa.
Primary Key (Kunci Utama) adalah satu atau sekumpulan atribut yang secara unik mengidentifikasi setiap baris data dalam tabel.
Foreign Key (Kunci Tamu) adalah atribut pada suatu tabel yang merujuk pada Primary Key tabel lain untuk membentuk hubungan relasional.
                """.strip()
            )
            session.add(sub1)
            await session.commit()

            # Seed initial validated questions for sub1
            q1 = Question(
                segment_level="subchapter",
                subchapter_id=sub1.id,
                question_type="pg",
                question_text="Atribut unik yang mengidentifikasi secara pasti setiap baris record dalam tabel relasional disebut...",
                options='["A. Foreign Key", "B. Primary Key", "C. Composite Attribute", "D. Alternate Key"]',
                correct_option="B",
                answer_key=None,
                is_validated=True
            )
            q2 = Question(
                segment_level="subchapter",
                subchapter_id=sub1.id,
                question_type="essay",
                question_text="Jelaskan perbedaan mendasar antara Primary Key dan Foreign Key beserta perannya dalam menjaga integritas data!",
                options=None,
                correct_option=None,
                answer_key="Primary Key berfungsi sebagai identifikasi unik per baris record dalam tabel utama, sedangkan Foreign Key adalah kunci tamu yang merujuk pada Primary Key tabel lain untuk menjaga integritas referensial (referential integrity).",
                is_validated=True
            )
            session.add_all([q1, q2])
            await session.commit()

        print("[Seed Success] Default database accounts and sample data initialized successfully!")

if __name__ == "__main__":
    asyncio.run(seed_data())
