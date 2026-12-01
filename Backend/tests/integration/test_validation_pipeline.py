
from openpyxl import Workbook
from openpyxl.comments import Comment

from excel import writer
from rules.config_loader import RuleConfiguration
from rules.general_model import AllowedValue, DataType, ValidationRule

from openpyxl.workbook.defined_name import DefinedName

def test_process_workbook_integrates_helper_sheet_and_dropdown(
    monkeypatch,
):
    # 1. Preparar una regla que contiene un catálogo.
    rule = ValidationRule(
        column_name="CODIGO_PROGRAMA",
        datatype=DataType.TEXT,
        required=True,
        allowed_values=[
            AllowedValue(
                code="101",
                label="Ingeniería de Sistemas",
            ),
            AllowedValue(
                code="102",
                label="Ingeniería Industrial",
            ),
        ],
    )

    # 2. Preparar la configuración mínima de la plantilla.
    configuration = RuleConfiguration(
        sheet_configurations={
            "INSCRITOS": {
                "validations": {},
                "catalogs": {},
            },
        },
        business_rules={},
    )

    # 3. Aislar la detección de plantilla y la carga YAML.
    monkeypatch.setattr(
        writer,
        "detect_templates",
        lambda sheet_names: ["PLANTILLA_PRUEBA"],
    )

    monkeypatch.setattr(
        writer,
        "load_rule_configuration",
        lambda template_name: configuration,
    )

    # 4. Aislar la interpretación del comentario.
    # El resto del proceso utilizará la regla real.
    monkeypatch.setattr(
        writer,
        "interpret_comment",
        lambda *args, **kwargs: rule,
    )

    # 5. Crear un libro Excel de prueba.
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "INSCRITOS"

    header = worksheet.cell(
        row=1,
        column=1,
        value="CODIGO_PROGRAMA",
    )
    header.comment = Comment(
        "Campo con catálogo de programas.",
        "Prueba",
    )

    # 6. Ejecutar el proceso real de generación.
    reports = writer.process_workbook(workbook)

    # 7. Comprobar que se creó la hoja auxiliar.
    assert "_Listas_Auxiliares" in workbook.sheetnames

    helper_sheet = workbook["_Listas_Auxiliares"]

    assert helper_sheet.sheet_state == "hidden"

    # 8. Comprobar que los códigos y las descripciones
    # se escribieron correctamente.
    assert helper_sheet["A2"].value == "101"
    assert helper_sheet["B2"].value == "Ingeniería de Sistemas"

    assert helper_sheet["A3"].value == "102"
    assert helper_sheet["B3"].value == "Ingeniería Industrial"

    # 9. Comprobar que se creó el nombre definido.
    defined_name = "Lista_CODIGO_PROGRAMA"

    assert defined_name in workbook.defined_names

    defined_range = workbook.defined_names[defined_name]

    assert defined_range.attr_text == (
        "'_Listas_Auxiliares'!$A$2:$A$3"
    )

    # 10. Comprobar que la lista desplegable utiliza
    # el nombre definido creado por la hoja auxiliar.
    validations = worksheet.data_validations.dataValidation

    assert len(validations) == 1

    dropdown = validations[0]

    assert dropdown.type == "list"
    assert dropdown.formula1 == f"={defined_name}"
    assert dropdown.allow_blank is False

    # La validación debe aplicarse desde la fila 2.
    assert "A2:A1048576" in str(dropdown.sqref)

    # 11. Comprobar que el reporte registra la lista.
    assert len(reports) == 1

    assert reports[0].column_name == "CODIGO_PROGRAMA"
    assert "lista_desplegable" in reports[0].validations_applied


def test_process_workbook_does_not_create_dropdown_without_allowed_values(
    monkeypatch,
):
    # 1. Regla sin catálogo ni restricciones de longitud.
    rule = ValidationRule(
        column_name="OBSERVACIONES",
        datatype=DataType.TEXT,
        required=False,
        allowed_values=[],
    )

    # 2. Configuración mínima de la plantilla.
    configuration = RuleConfiguration(
        sheet_configurations={
            "INSCRITOS": {
                "validations": {},
                "catalogs": {},
            },
        },
        business_rules={},
    )

    # 3. Aislar las dependencias externas del proceso.
    monkeypatch.setattr(
        writer,
        "detect_templates",
        lambda sheet_names: ["PLANTILLA_PRUEBA"],
    )

    monkeypatch.setattr(
        writer,
        "load_rule_configuration",
        lambda template_name: configuration,
    )

    monkeypatch.setattr(
        writer,
        "interpret_comment",
        lambda *args, **kwargs: rule,
    )

    # 4. Crear el libro de prueba.
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "INSCRITOS"

    header = worksheet.cell(
        row=1,
        column=1,
        value="OBSERVACIONES",
    )
    header.comment = Comment(
        "Campo de texto libre.",
        "Prueba",
    )

    # 5. Ejecutar el proceso real.
    reports = writer.process_workbook(workbook)

    # 6. La hoja auxiliar puede existir, pero debe estar vacía.
    assert "_Listas_Auxiliares" in workbook.sheetnames

    helper_sheet = workbook["_Listas_Auxiliares"]

    assert helper_sheet.sheet_state == "hidden"
    assert helper_sheet["A1"].value is None

    # 7. No debe existir ningún nombre definido para un catálogo.
    catalog_names = [
        name
        for name in workbook.defined_names
        if name.startswith("Lista_")
    ]

    assert catalog_names == []

    # 8. No debe generarse ninguna validación desplegable.
    assert len(worksheet.data_validations.dataValidation) == 0

    # 9. El reporte debe registrar la columna procesada,
    # pero sin indicar una lista desplegable.
    assert len(reports) == 1

    report = reports[0]

    assert report.column_name == "OBSERVACIONES"
    assert "lista_desplegable" not in report.validations_applied
    assert report.validations_applied == []


def test_process_workbook_keeps_different_catalogs_separate(
    monkeypatch,
):
    # Catálogo para programas académicos.
    program_rule = ValidationRule(
        column_name="CODIGO_PROGRAMA",
        datatype=DataType.TEXT,
        required=True,
        allowed_values=[
            AllowedValue("101", "Ingeniería de Sistemas"),
            AllowedValue("102", "Ingeniería Industrial"),
        ],
    )

    # Catálogo para metodologías.
    modality_rule = ValidationRule(
        column_name="METODOLOGIA",
        datatype=DataType.TEXT,
        required=True,
        allowed_values=[
            AllowedValue("P", "Presencial"),
            AllowedValue("V", "Virtual"),
            AllowedValue("D", "Distancia"),
        ],
    )

    configuration = RuleConfiguration(
        sheet_configurations={
            "INSCRITOS": {
                "validations": {},
                "catalogs": {},
            },
        },
        business_rules={},
    )

    monkeypatch.setattr(
        writer,
        "detect_templates",
        lambda sheet_names: ["PLANTILLA_PRUEBA"],
    )

    monkeypatch.setattr(
        writer,
        "load_rule_configuration",
        lambda template_name: configuration,
    )

    # Seleccionar la regla según el encabezado.
    def fake_interpret_comment(*args, **kwargs):
        column_name = args[0]

        if column_name == "CODIGO_PROGRAMA":
            return program_rule

        if column_name == "METODOLOGIA":
            return modality_rule

        raise AssertionError(
            f"Columna inesperada: {column_name}"
        )

    monkeypatch.setattr(
        writer,
        "interpret_comment",
        fake_interpret_comment,
    )

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "INSCRITOS"

    headers = [
        "CODIGO_PROGRAMA",
        "METODOLOGIA",
    ]

    for column, header_name in enumerate(headers, start=1):
        cell = worksheet.cell(
            row=1,
            column=column,
            value=header_name,
        )
        cell.comment = Comment(
            f"Campo {header_name}",
            "Prueba",
        )

    reports = writer.process_workbook(workbook)

    # Comprobar que existen ambos nombres definidos.
    program_name = "Lista_CODIGO_PROGRAMA"
    modality_name = "Lista_METODOLOGIA"

    assert program_name in workbook.defined_names
    assert modality_name in workbook.defined_names

    # Comprobar que cada nombre apunta a su propio rango.
    assert (
        workbook.defined_names[program_name].attr_text
        == "'_Listas_Auxiliares'!$A$2:$A$3"
    )

    assert (
        workbook.defined_names[modality_name].attr_text
        == "'_Listas_Auxiliares'!$C$2:$C$4"
    )

    # Comprobar los datos de ambos catálogos.
    helper_sheet = workbook["_Listas_Auxiliares"]

    assert helper_sheet["A2"].value == "101"
    assert helper_sheet["A3"].value == "102"

    assert helper_sheet["C2"].value == "P"
    assert helper_sheet["C3"].value == "V"
    assert helper_sheet["C4"].value == "D"

    # Comprobar que cada columna tenga su propia validación.
    validations = worksheet.data_validations.dataValidation

    assert len(validations) == 2

    formulas = {
        str(validation.sqref): validation.formula1
        for validation in validations
    }

    assert formulas["A2:A1048576"] == f"={program_name}"
    assert formulas["B2:B1048576"] == f"={modality_name}"

    # Comprobar que ambas columnas quedaron registradas.
    assert len(reports) == 2

    assert {
        report.column_name for report in reports
    } == {
        "CODIGO_PROGRAMA",
        "METODOLOGIA",
    }


def test_process_workbook_rebuilds_existing_helper_sheet(
    monkeypatch,
):
    rule = ValidationRule(
        column_name="CODIGO_PROGRAMA",
        datatype=DataType.TEXT,
        required=True,
        allowed_values=[
            AllowedValue("201", "Ingeniería de Software"),
            AllowedValue("202", "Ingeniería Electrónica"),
        ],
    )

    configuration = RuleConfiguration(
        sheet_configurations={
            "INSCRITOS": {
                "validations": {},
                "catalogs": {},
            },
        },
        business_rules={},
    )

    monkeypatch.setattr(
        writer,
        "detect_templates",
        lambda sheet_names: ["PLANTILLA_PRUEBA"],
    )

    monkeypatch.setattr(
        writer,
        "load_rule_configuration",
        lambda template_name: configuration,
    )

    monkeypatch.setattr(
        writer,
        "interpret_comment",
        lambda *args, **kwargs: rule,
    )

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "INSCRITOS"

    header = worksheet.cell(
        row=1,
        column=1,
        value="CODIGO_PROGRAMA",
    )
    header.comment = Comment(
        "Catálogo actualizado.",
        "Prueba",
    )

    # Simular una hoja auxiliar de una ejecución anterior.
    helper_sheet = workbook.create_sheet(
        "_Listas_Auxiliares"
    )

    helper_sheet["A1"] = "CATALOGO_ANTERIOR"
    helper_sheet["A2"] = "CODIGO_OBSOLETO"
    helper_sheet["D10"] = "DATO_QUE_NO_DEBE_PERMANECER"

    helper_sheet.sheet_state = "visible"

    # Simular también un nombre definido antiguo.
    workbook.defined_names.add(
        DefinedName(
            "Lista_CODIGO_ANTERIOR",
            attr_text="'_Listas_Auxiliares'!$A$2:$A$2",
        )
    )

    # Ejecutar el procesamiento.
    reports = writer.process_workbook(workbook)

    # La hoja auxiliar existente debe reutilizarse.
    assert workbook.sheetnames.count(
        "_Listas_Auxiliares"
    ) == 1

    helper_sheet = workbook["_Listas_Auxiliares"]

    # Debe quedar oculta.
    assert helper_sheet.sheet_state == "hidden"

    # Los datos anteriores deben haber sido eliminados.
    assert helper_sheet["A1"].value == (
        "CODIGO_PROGRAMA (código)"
    )
    assert helper_sheet["A2"].value == "201"
    assert helper_sheet["A3"].value == "202"

    assert helper_sheet["D10"].value is None

    # El nombre anterior debe desaparecer.
    assert (
        "Lista_CODIGO_ANTERIOR"
        not in workbook.defined_names
    )

    # El nombre actual debe apuntar al nuevo rango.
    assert "Lista_CODIGO_PROGRAMA" in workbook.defined_names

    assert (
        workbook.defined_names[
            "Lista_CODIGO_PROGRAMA"
        ].attr_text
        == "'_Listas_Auxiliares'!$A$2:$A$3"
    )

    assert len(reports) == 1


def test_process_workbook_does_not_duplicate_validations_on_reprocessing(
    monkeypatch,
):
    rule = ValidationRule(
        column_name="CODIGO_PROGRAMA",
        datatype=DataType.TEXT,
        required=True,
        allowed_values=[
            AllowedValue("101", "Ingeniería de Sistemas"),
            AllowedValue("102", "Ingeniería Industrial"),
        ],
    )

    configuration = RuleConfiguration(
        sheet_configurations={
            "INSCRITOS": {
                "validations": {},
                "catalogs": {},
            },
        },
        business_rules={},
    )

    monkeypatch.setattr(
        writer,
        "detect_templates",
        lambda sheet_names: ["PLANTILLA_PRUEBA"],
    )

    monkeypatch.setattr(
        writer,
        "load_rule_configuration",
        lambda template_name: configuration,
    )

    monkeypatch.setattr(
        writer,
        "interpret_comment",
        lambda *args, **kwargs: rule,
    )

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "INSCRITOS"

    header = worksheet.cell(
        row=1,
        column=1,
        value="CODIGO_PROGRAMA",
    )
    header.comment = Comment(
        "Campo con catálogo de programas.",
        "Prueba",
    )

    # Primera ejecución.
    first_reports = writer.process_workbook(workbook)

    first_validation_count = len(
        worksheet.data_validations.dataValidation
    )

    assert first_validation_count == 1
    assert len(first_reports) == 1

    # Segunda ejecución sobre el mismo libro.
    second_reports = writer.process_workbook(workbook)

    second_validation_count = len(
        worksheet.data_validations.dataValidation
    )

    # El procesamiento repetido no debe duplicar validaciones.
    assert second_validation_count == first_validation_count

    assert len(second_reports) == 1

    # La hoja auxiliar debe seguir teniendo un solo catálogo.
    helper_sheet = workbook["_Listas_Auxiliares"]

    assert helper_sheet["A2"].value == "101"
    assert helper_sheet["A3"].value == "102"

    assert len(workbook.defined_names) == 1
