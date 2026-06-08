from abc import ABC, abstractmethod
from enum import Enum
from typing import List, Iterator, Any, Union
from functools import total_ordering

# BAGIAN 1: CUSTOM EXCEPTIONS (Hierarki Exception)
class SmartHomeException(Exception):
    """Base exception untuk seluruh error pada sistem Smart Home."""
    pass

class DayaBerlebihError(SmartHomeException):
    """Dilemparkan ketika total daya perangkat melebihi kapasitas rumah."""
    pass

class PerangkatTidakDitemukanError(SmartHomeException):
    """Dilemparkan ketika mencari perangkat yang tidak ada di ruangan."""
    pass

class StateTransisiError(SmartHomeException):
    """Dilemparkan ketika terjadi transisi status perangkat yang tidak valid."""
    pass


# BAGIAN 2: STATE MACHINE (Siklus Hidup Objek)
class PerangkatState(Enum):
    MATI = 1
    MENYALA = 2
    STANDBY = 3
    HEMAT_DAYA = 4
    ERROR = 5

class StateMachine:
    """Mesin status untuk mengatur siklus hidup perangkat dengan validasi transisi."""
    def __init__(self) -> None:
        self._state: PerangkatState = PerangkatState.MATI

    @property
    def current_state(self) -> PerangkatState:
        return self._state

    def ubah_state(self, state_baru: PerangkatState) -> None:
        """Mengubah status perangkat dengan aturan transisi ketat."""
        if self._state == PerangkatState.ERROR and state_baru != PerangkatState.MATI:
            raise StateTransisiError("Perangkat ERROR harus dimatikan terlebih dahulu (Reset).")
        
        if self._state == PerangkatState.MATI and state_baru not in [PerangkatState.MENYALA, PerangkatState.ERROR]:
            raise StateTransisiError("Dari MATI hanya bisa MENYALA.")
            
        self._state = state_baru


# BAGIAN 3: STRATEGY PATTERN (OCP - Notifikasi)
class NotifikasiStrategy(ABC):
    """Antarmuka (Interface) abstrak untuk sistem notifikasi."""
    @abstractmethod
    def kirim(self, pesan: str) -> None:
        pass

class EmailNotifikasi(NotifikasiStrategy):
    def kirim(self, pesan: str) -> None:
        print(f"[EMAIL SEND] 📧 {pesan}")

class WhatsAppNotifikasi(NotifikasiStrategy):
    def kirim(self, pesan: str) -> None:
        print(f"[WA SEND] 💬 {pesan}")


# BAGIAN 4: MIXINS (Multiple Inheritance)
class KoneksiWiFiMixin:
    """Mixin untuk menambahkan fungsionalitas jaringan nirkabel pada perangkat."""
    def __init__(self, ip_address: str = "0.0.0.0", **kwargs: Any) -> None:
        super().__init__(**kwargs)  # Meneruskan ke kelas berikutnya dalam MRO
        self._ip_address = ip_address

    def cek_koneksi(self) -> str:
        return f"Terhubung ke WiFi (IP: {self._ip_address})"

class PenjadwalanMixin:
    """Mixin untuk menambahkan fitur penjadwalan nyala/mati otomatis."""
    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._jadwal: List[str] = []

    def tambah_jadwal(self, waktu: str) -> None:
        self._jadwal.append(waktu)


# BAGIAN 5: HIERARKI PEWARISAN 3 LEVEL & ABSTRAKSI
# --- LEVEL 1 (Base Abstract Class) ---
class PerangkatElektronik(ABC):
    """Level 1: Blueprint dasar semua perangkat elektronik."""
    def __init__(self, id_perangkat: str, nama: str, daya: int, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._id = id_perangkat
        self._nama = nama
        self.__daya = daya  # Private atribut
        self._state_machine = StateMachine()

    @property
    def daya(self) -> int:
        """Getter daya: mengembalikan 0 jika perangkat mati/standby penuh."""
        if self._state_machine.current_state in [PerangkatState.MATI, PerangkatState.ERROR]:
            return 0
        elif self._state_machine.current_state == PerangkatState.HEMAT_DAYA:
            return int(self.__daya * 0.5)
        return self.__daya

    @property
    def nama(self) -> str:
        return self._nama

    def nyalakan(self) -> None:
        self._state_machine.ubah_state(PerangkatState.MENYALA)

    def matikan(self) -> None:
        self._state_machine.ubah_state(PerangkatState.MATI)

    @abstractmethod
    def beroperasi(self) -> str:
        """Method abstrak (Polimorfisme) yang wajib diisi subclass."""
        pass

# --- LEVEL 2 (Intermediate Class) ---
class AlatPendingin(PerangkatElektronik):
    """Level 2: Kelas spesifik untuk alat pengatur suhu ruangan."""
    def __init__(self, suhu_target: int, id_perangkat: str, nama: str, daya: int, **kwargs: Any) -> None:
        super().__init__(id_perangkat=id_perangkat, nama=nama, daya=daya, **kwargs)
        self._suhu_target = suhu_target

    @property
    def suhu_target(self) -> int:
        return self._suhu_target

# --- LEVEL 3 (Concrete Class with Multiple Inheritance) ---
class ACPintar(AlatPendingin, KoneksiWiFiMixin, PenjadwalanMixin):
    """Level 3: AC Pintar yang mewarisi Alat Pendingin dan 2 Mixin."""
    def __init__(self, mode: str, suhu_target: int, id_perangkat: str, nama: str, daya: int, ip_address: str) -> None:
        # Menggunakan super() dengan kwargs untuk Resolusi MRO yang aman
        super().__init__(suhu_target=suhu_target, id_perangkat=id_perangkat, nama=nama, daya=daya, ip_address=ip_address)
        self._mode = mode

    def beroperasi(self) -> str:
        if self._state_machine.current_state == PerangkatState.MENYALA:
            return f"❄️ AC {self.nama} aktif di suhu {self.suhu_target}°C (Mode: {self._mode}). {self.cek_koneksi()}"
        return f"AC {self.nama} sedang tidak aktif."


# BAGIAN 6: KELAS KOLEKSI (Dunder Methods komplit)
@total_ordering
class Ruangan:
    """Kelas koleksi (Komposisi) untuk menyimpan perangkat dengan magic methods."""
    def __init__(self, nama_ruangan: str) -> None:
        self.nama_ruangan = nama_ruangan
        self.__perangkat: List[PerangkatElektronik] = []

    def __add__(self, perangkat: PerangkatElektronik) -> 'Ruangan':
        self.__perangkat.append(perangkat)
        return self
    
    def hapus_perangkat(self, nama_perangkat: str) -> None:
        """Menghapus perangkat dari ruangan (Pemenuhan fitur DELETE pada CRUD)."""
        for alat in self.__perangkat:
            if alat.nama == nama_perangkat:
                self.__perangkat.remove(alat)
                return
        raise PerangkatTidakDitemukanError(f"Perangkat {nama_perangkat} tidak ditemukan.")
    
    def __iter__(self) -> Iterator[PerangkatElektronik]:
        return iter(self.__perangkat)

    def __len__(self) -> int:
        return len(self.__perangkat)

    def __contains__(self, nama_perangkat: str) -> bool:
        return any(p.nama == nama_perangkat for p in self.__perangkat)

    def __getitem__(self, index: int) -> PerangkatElektronik:
        return self.__perangkat[index]

    @property
    def total_daya(self) -> int:
        return sum(p.daya for p in self.__perangkat)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Ruangan): return NotImplemented
        return self.total_daya == other.total_daya

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Ruangan): return NotImplemented
        return self.total_daya < other.total_daya

    def __hash__(self) -> int:
        return hash(self.nama_ruangan)

    def __format__(self, format_spec: str) -> str:
        if format_spec == "short":
            return f"{self.nama_ruangan} ({len(self)} Alat)"
        elif format_spec == "power":
            return f"{self.nama_ruangan} - Konsumsi: {self.total_daya}W"
        else:
            return f"Ruangan: {self.nama_ruangan} | Total Perangkat: {len(self)} | Daya: {self.total_daya}W"


# BAGIAN 7: RELASI AGREGASI & FACADE PATTERN
class Pemilik:
    """Kelas Agregasi yang bisa ada tanpa kelas Rumah."""
    def __init__(self, nama: str, kontak: str) -> None:
        self.nama = nama
        self.kontak = kontak

class SmartHomeFacade:
    """Orchestrator utama yang menyatukan semua subsistem (Facade Pattern)."""
    def __init__(self, pemilik: Pemilik, batas_daya: int, notifikasi: NotifikasiStrategy) -> None:
        self.pemilik = pemilik # Agregasi
        self.__batas_daya = batas_daya
        self.__ruangan: List[Ruangan] = [] # Komposisi
        self.notifikasi = notifikasi # Komposisi (Strategy)

    def tambah_ruangan(self, ruangan: Ruangan) -> None:
        self.__ruangan.append(ruangan)

    def evaluasi_sistem(self) -> None:
        """Memeriksa total daya seluruh rumah. Jika berlebih, trigger exception."""
        total = sum(r.total_daya for r in self.__ruangan)
        print(f"\n[SISTEM] Pemakaian Daya Rumah: {total}W / {self.__batas_daya}W")
        
        if total > self.__batas_daya:
            self.notifikasi.kirim(f"Bahaya {self.pemilik.nama}! Daya {total}W melebihi batas {self.__batas_daya}W.")
            raise DayaBerlebihError(f"Overload Listrik: {total} Watt")
        else:
            self.notifikasi.kirim("Sistem kelistrikan stabil.")

    def nyalakan_rumah(self) -> None:
        print("\n=== MENGAKTIFKAN SELURUH PERANGKAT ===")
        for ruangan in self.__ruangan:
            for alat in ruangan:
                alat.nyalakan()
                print(alat.beroperasi())


# BAGIAN 8: PENGUJIAN & DEMONSTRASI (MAIN)
if __name__ == "__main__":
    try:
        print("=== VERIFIKASI MRO (Multiple Inheritance) ===")
        # Verifikasi urutan pewarisan ACPintar
        print([cls.__name__ for cls in ACPintar.__mro__]) 

        # 1. Inisialisasi Subsistem (Strategy & Agregasi)
        wa_notif = WhatsAppNotifikasi()
        pemilik_kim = Pemilik("Kim", "08123456789")

        # 2. Inisialisasi Facade
        sistem_rumah = SmartHomeFacade(pemilik_kim, 2200, wa_notif)

        # 3. Membuat Ruangan dan Perangkat
        kamar_utama = Ruangan("Kamar Utama")
        ruang_tamu = Ruangan("Ruang Tamu")

        ac_kamar = ACPintar(mode="Cool", suhu_target=18, id_perangkat="AC-01", nama="Daikin 1PK", daya=800, ip_address="192.168.1.5")
        ac_tamu = ACPintar(mode="Dry", suhu_target=24, id_perangkat="AC-02", nama="Samsung 2PK", daya=1500, ip_address="192.168.1.6")

        # Menggunakan Operator Overloading (__add__)
        kamar_utama += ac_kamar
        ruang_tamu += ac_tamu

        sistem_rumah.tambah_ruangan(kamar_utama)
        sistem_rumah.tambah_ruangan(ruang_tamu)

        # 4. Pengujian Dunder Methods Kelas Koleksi
        print("\n=== PENGUJIAN DUNDER METHOD ===")
        print(f"Format 'short': {format(kamar_utama, 'short')}")
        print(f"Format 'power': {format(ruang_tamu, 'power')}")
        print(f"Bandingkan Daya (Kamar < Tamu)?: {kamar_utama < ruang_tamu}")
        print(f"Apakah 'Daikin 1PK' ada di Kamar Utama?: {'Daikin 1PK' in kamar_utama}")

        # 5. Simulasi Utama (Akan memicu Exception karena 800 + 1500 = 2300W > 2200W)
        sistem_rumah.nyalakan_rumah()
        sistem_rumah.evaluasi_sistem()

    except StateTransisiError as e:
        print(f"❌ ERROR STATE: {e}")
    except DayaBerlebihError as e:
        print(f"⚡ ERROR KELISTRIKAN: {e}")
        print("-> Menginisialisasi Protokol Pemadaman Darurat...")
    except Exception as e:
        print(f"Terjadi kesalahan sistem: {e}")