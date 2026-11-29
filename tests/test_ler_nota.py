# pathlib é uma biblioteca que ajuda a lidar com caminhos de arquivos e diretórios de forma mais fácil e intuitiva. patyh.Path é uma classe dentro dessa biblioteca que representa um caminho de arquivo ou diretório. Ela permite criar, manipular e acessar arquivos e pastas de maneira mais conveniente do que usando strings simples.
from pathlib import Path

import pytest

from ler_nota import NotaInvalida, conferir, ler_nota


# Teste da função ler_nota
def test_le_nota_1532():
    nota = ler_nota(
        Path("notas_exemplo/NFe_35260945678901000123550010000015321000015325.xml")
    )

    # Verifica se os valores lidos da nota estão corretos
    assert nota["numero"] == "1532"
    assert nota["fornecedor"] == "DISTRIBUIDORA ALFA ELETRONICOS LTDA"
    assert len(nota["produtos"]) == 3
    assert nota["valor_nota"] == 749.5


def test_totais_batem():
    for arquivo in sorted(Path("notas_exemplo").glob("*.xml")):
        nota = ler_nota(arquivo)
        print(
            f"Nota {nota['numero']} do fornecedor {nota['fornecedor']} lida com sucesso!"
        )

        total_calculado = round(
            sum(produto["valor_total"] for produto in nota["produtos"]), 2
        )
        assert total_calculado == round(nota["total_produtos"], 2), (
            f"Erro na nota {nota['numero']}: total calculado não bate com o valor da nota."
        )
        assert conferir(nota) == [], f"Nota {nota['numero']}: {conferir(nota)}"


def test_emitente_com_cpf(tmp_path):
    # Produtor rural: troca o CNPJ do emitente por um CPF
    original = Path(
        "notas_exemplo/NFe_35260945678901000123550010000015321000015325.xml"
    )
    xml = original.read_text(encoding="utf-8")
    inicio = xml.index("<CNPJ>", xml.index("<emit>"))
    fim = xml.index("</CNPJ>", inicio) + len("</CNPJ>")
    xml = xml[:inicio] + "<CPF>12345678909</CPF>" + xml[fim:]
    arquivo = tmp_path / "nota_cpf.xml"
    arquivo.write_text(xml, encoding="utf-8")

    nota = ler_nota(arquivo)

    assert nota["cnpj_fornecedor"] == "12345678909"


def test_xml_quebrado_avisa_em_vez_de_travar(tmp_path):
    arquivo = tmp_path / "quebrado.xml"
    arquivo.write_text("<nfeProc><NFe>sem fechar", encoding="utf-8")

    with pytest.raises(NotaInvalida):
        ler_nota(arquivo)



def test_conferencia_com_desconto_e_ipi(tmp_path):
    # Nota 1532: produtos 714,50 + frete 35,00. Acrescentamos desconto 20,00 e IPI 50,00.
    original = Path("notas_exemplo/NFe_35260945678901000123550010000015321000015325.xml")
    xml = original.read_text(encoding="utf-8")
    xml = xml.replace("<vDesc>0.00</vDesc>", "<vDesc>20.00</vDesc><vIPI>50.00</vIPI>")
    xml = xml.replace("<vNF>749.50</vNF>", "<vNF>779.50</vNF>")  # 714,50 - 20 + 35 + 50
    arquivo = tmp_path / "nota_ipi.xml"
    arquivo.write_text(xml, encoding="utf-8")

    assert conferir(ler_nota(arquivo)) == []


def test_conferencia_acusa_total_errado(tmp_path):
    original = Path("notas_exemplo/NFe_35260945678901000123550010000015321000015325.xml")
    xml = original.read_text(encoding="utf-8").replace("<vNF>749.50</vNF>", "<vNF>800.00</vNF>")
    arquivo = tmp_path / "nota_errada.xml"
    arquivo.write_text(xml, encoding="utf-8")

    problemas = conferir(ler_nota(arquivo))

    assert len(problemas) == 1
    assert "800.00" in problemas[0]