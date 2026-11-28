"""Temporário (28/11/2026): pendência sobre o Moodle de cursos abertos do IFRS (código de spam escondido)."""
import sys
sys.path.insert(0, ".")
from base import Base, registar_pendencia
base = Base()
registar_pendencia(base,
    ("IFRS – cursos gratuitos e abertos (moodle.ifrs.edu.br, centenas de cursos EAD sem seleção): todas as páginas do Moodle, "
     "incluindo as dos cursos, têm escondido no fim um bloco invisível (display:none) com dezenas de links de apostas "
     "(«slot gacor», «rajabandot», «togel») — sinal de que o site foi invadido. Nada foi publicado. Decidir se o projeto pode "
     "mandar pessoas para este site e, se quiser, avisar o IFRS (Fale conosco do Moodle)."),
    "Se o IFRS limpou o site e se se pode criar o leitor dos cursos abertos do IFRS.",
    "https://moodle.ifrs.edu.br/course/index.php?categoryid=34", origem="claude (28/11/2026)")
base.guardar()
print("pendência registada")
