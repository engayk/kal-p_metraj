import streamlit as st
import ezdxf
from ezdxf.path import from_hatch
import math
import tempfile
import os

# --- ARAYÜZ AYARLARI ---
st.set_page_config(page_title="Kalıp Metraj Motoru v1.2", page_icon="🏗️")

st.title("🏗️ Akıllı Kalıp Metraj Motoru")
st.markdown("DXF içindeki katmanları otomatik tarar ve seçtiğiniz katmanlara göre metraj çıkarır.")

# --- DOSYA YÜKLEME (Katmanları okumak için önce dosya lazım) ---
yuklenen_dosya = st.file_uploader("DXF Dosyasını Yükleyin", type=['dxf'])

if yuklenen_dosya:
    with tempfile.NamedTemporaryFile(delete=False, suffix=".dxf") as tmp:
        tmp.write(yuklenen_dosya.getvalue())
        tmp_path = tmp.name

    try:
        # Dosyayı oku
        doc = ezdxf.readfile(tmp_path)
        msp = doc.modelspace()
        
        # 1. TÜM KATMANLARI OTOMATİK TARAMA
        mevcut_katmanlar = [layer.dxf.name for layer in doc.layers]
        mevcut_katmanlar.sort() # Alfabetik sırala

        # --- YAN MENÜ AYARLARI ---
        with st.sidebar:
            st.header("⚙️ Ayarlar")
            
            # Katman Seçimi (Çoklu seçim yapılabilir)
            secilen_katmanlar = st.multiselect(
                "Hesaplanacak Katmanları Seçin",
                options=mevcut_katmanlar,
                default=[] # Başlangıçta boş gelsin
            )
            
            # Birim ve Yükseklik
            cizim_birimi = st.selectbox("Çizim Birimi", ["Metre (m)", "Santimetre (cm)", "Milimetre (mm)"], index=1)
            birim_katsayisi = {"Metre (m)": 1.0, "Santimetre (cm)": 0.01, "Milimetre (mm)": 0.001}[cizim_birimi]
            kat_yuksekligi = st.number_input("Kat Yüksekliği (m)", min_value=0.0, value=3.0, step=0.1)

        if not secilen_katmanlar:
            st.warning("Lütfen sol taraftaki menüden en az bir katman seçin.")
        else:
            # --- HESAPLAMA MOTORU ---
            toplam_cevre_birim = 0.0
            hatch_sayisi = 0
            poly_sayisi = 0

            # Seçilen katmanları büyük harfe çevirerek karşılaştırma için hazırla
            secilen_katmanlar_upper = [s.upper() for s in secilen_katmanlar]

            for entity in msp:
                if entity.dxf.layer.upper() in secilen_katmanlar_upper:
                    
                    # HATCH (TARAMA)
                    if entity.dxftype() == 'HATCH':
                        try:
                            paths = from_hatch(entity)
                            for path in paths:
                                points = list(path.flattening(distance=0.01))
                                for i in range(len(points) - 1):
                                    toplam_cevre_birim += math.dist((points[i].x, points[i].y), (points[i+1].x, points[i+1].y))
                            hatch_sayisi += 1
                        except:
                            continue
                    
                    # POLYLINE
                    elif entity.dxftype() == 'LWPOLYLINE':
                        points = entity.get_points('xy')
                        p_len = 0.0
                        for i in range(len(points) - 1):
                            p_len += math.dist(points[i], points[i+1])
                        if entity.closed:
                            p_len += math.dist(points[-1], points[0])
                        toplam_cevre_birim += p_len
                        poly_sayisi += 1

            # Sonuçlar
            toplam_cevre_metre = toplam_cevre_birim * birim_katsayisi
            total_kalip_alani = toplam_cevre_metre * kat_yuksekligi

            st.success(f"Hesaplama Tamamlandı: {', '.join(secilen_katmanlar)}")
            
            c1, c2, c3 = st.columns(3)
            c1.metric("Okunan Hatch", f"{hatch_sayisi} Adet")
            c2.metric("Toplam Çevre", f"{toplam_cevre_metre:.2f} m")
            c3.metric("Toplam Kalıp Alanı", f"{total_kalip_alani:.2f} m²")

            # Excel formatına yakın bir detay tablosu
            st.divider()
            st.write("### 📊 Detaylı Analiz")
            st.dataframe({
                "Parametre": ["Seçilen Katmanlar", "Çizim Birimi", "Toplam Çizgi Uzunluğu", "Net Çevre (m)", "Kat Yüksekliği", "Nihai Kalıp Alanı"],
                "Değer": [str(secilen_katmanlar), cizim_birimi, f"{toplam_cevre_birim:.2f}", f"{toplam_cevre_metre:.2f} m", f"{kat_yuksekligi} m", f"{total_kalip_alani:.2f} m²"]
            })

    except Exception as e:
        st.error(f"Dosya okuma hatası: {e}")
    finally:
        if 'tmp_path' in locals():
            os.remove(tmp_path)