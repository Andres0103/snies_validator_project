import { Component, OnInit, inject, ChangeDetectorRef, ElementRef, ViewChild, HostListener } from '@angular/core';

import { ActivatedRoute, Router } from '@angular/router';

import { ValidationHistoryService } from '../../core/services/validation-history.service';

import {
  LocalValidationRecord,
  StoredValidationFile,
} from '../../core/models/validation-history.model';

import { ValidationIssue } from '../../core/models/validation.model';

import { FormsModule } from '@angular/forms';

type ValidationModule = 'extension' | 'snies' | 'resources';

@Component({
  selector: 'app-history',
  standalone: true,
  imports: [FormsModule],
  templateUrl: './history.html',
  styleUrl: './history.scss',
})
export class History implements OnInit {
  // =========================================================
  // SERVICIOS
  // =========================================================

  private historyService = inject(ValidationHistoryService);

  private cdr = inject(ChangeDetectorRef);

  private route = inject(ActivatedRoute);

  private router = inject(Router);

  // =========================================================
  // MÓDULO ACTUAL
  // =========================================================

  private readonly modulo = this.route.snapshot.data['modulo'] as ValidationModule | undefined;

  private readonly extensionTemplates = new Set([
    'ACTIVIDAD_CULTURAL',
    'CONSULTORIA',
    'CURSOS',
    'EDUCACION_CONTINUA',
    'EVENTO_CULTURAL',
    'PROYECTOS_EXTENSION',
    'SERVICIOS_EXTENSION',
  ]);

  private readonly sniesTemplates = new Set([
    'ADMITIDOS',
    'INSCRITO_PROGRAMA',
    'INSCRITOS_RELACION_INSCRITOS',
  ]);

  private readonly resourceTemplates = new Set(['RECURSO_HISTORICO', 'ACTIVIDAD_BIENESTAR']);

  private get allowedTemplates(): Set<string> {
    if (this.modulo === 'extension') {
      return this.extensionTemplates;
    }

    if (this.modulo === 'snies') {
      return this.sniesTemplates;
    }

    if (this.modulo === 'resources') {
      return this.resourceTemplates;
    }

    return new Set();
  }

  // =========================================================
  // REFERENCIAS DOM
  // =========================================================

  @ViewChild('historyTop')
  private historyTop?: ElementRef<HTMLElement>;

  @ViewChild('dateFilter')
  private dateFilter?: ElementRef<HTMLElement>;

  @ViewChild('historyDetail')
  private historyDetail?: ElementRef<HTMLElement>;

  // =========================================================
  // PROPIEDADES DEL HISTORIAL
  // =========================================================

  validations: LocalValidationRecord[] = [];

  selectedValidation: LocalValidationRecord | null = null;

  /** Indica si el detalle se abrió desde Actividad reciente del dashboard. */
  openedFromDashboard = false;

  issues: ValidationIssue[] = [];

  // =========================================================
  // FILTROS DE INCIDENCIAS
  // =========================================================

  issueSearch = '';

  issueSeverity = 'all';

  issueFile = '';

  issueColumn = '';

  get issueFiles(): string[] {
    return [...new Set(this.issues.map((issue) => issue.nombre_archivo).filter(Boolean))].sort(
      (a, b) => a.localeCompare(b),
    );
  }

  get issueColumns(): string[] {
    return [...new Set(this.issues.map((issue) => issue.columna).filter(Boolean))].sort((a, b) =>
      a.localeCompare(b),
    );
  }

  // =========================================================
  // FILTRADO DE VALIDACIONES POR MÓDULO
  // =========================================================

  private filterValidationByModule(
    validation: LocalValidationRecord,
  ): LocalValidationRecord | null {
    // La ruta general conserva todos los registros.
    if (!this.modulo) {
      return validation;
    }

    const moduleFiles = (validation.archivos ?? []).filter(
      (file) => file.plantilla !== null && this.allowedTemplates.has(file.plantilla),
    );

    // Si no contiene archivos del módulo, no aparece.
    if (moduleFiles.length === 0) {
      return null;
    }

    // Identificamos los archivos pertenecientes al módulo.
    const fileNames = new Set(moduleFiles.map((file) => file.nombre_archivo));

    // Filtramos las incidencias por archivo.
    const moduleIssues = (validation.issues ?? []).filter((issue) =>
      fileNames.has(issue.nombre_archivo),
    );

    // Recuperamos únicamente las plantillas del módulo.
    const templates = [
      ...new Set(
        moduleFiles
          .map((file) => file.plantilla)
          .filter((template): template is string => !!template),
      ),
    ];

    // Filtramos también los archivos originales.
    const originalFiles = (validation.originalFiles ?? []).filter((file) =>
      fileNames.has(file.name),
    );

    // Identificamos los archivos marcados correspondientes.
    const markedFileNames = new Set(
      moduleFiles.map((file) => file.archivo_marcado).filter((name): name is string => !!name),
    );

    const generatedFiles = (validation.generatedFiles ?? []).filter((file) =>
      markedFileNames.has(file.name),
    );

    const processedFiles = moduleFiles.filter(
      (file) => file.estado !== 'PENDIENTE' && file.estado !== 'PROCESANDO',
    );

    const failedFiles = moduleFiles.filter((file) => file.estado === 'FALLIDO');

    return {
      ...validation,

      plantilla: templates.length === 1 ? templates[0] : null,

      plantillas: templates,

      archivos: moduleFiles,

      originalFiles,

      generatedFiles,

      issues: moduleIssues,

      total_archivos: moduleFiles.length,

      total_archivos_procesados: processedFiles.length,

      total_archivos_fallidos: failedFiles.length,

      total_archivos_validos: processedFiles.length - failedFiles.length,

      total_errores: moduleFiles.reduce((total, file) => total + file.total_errores, 0),

      total_advertencias: moduleFiles.reduce((total, file) => total + file.total_advertencias, 0),
    };
  }

  // =========================================================
  // NAVEGACIÓN A INCIDENCIAS
  // =========================================================

  goToIssues(validation: LocalValidationRecord): void {
    const route =
      this.modulo === 'snies'
        ? '/snies/issues'
        : this.modulo === 'extension'
          ? '/extension/issues'
          : this.modulo === 'resources'
            ? '/resources/issues'
            : '/issues';

    void this.router.navigate([route], {
      queryParams: {
        id: validation.id,
      },
    });
  }

  // =========================================================
  // CLASIFICACIÓN DE INCIDENCIAS
  // =========================================================

  private getIssueType(severity: string): 'error' | 'warning' | 'other' {
    const normalized = (severity ?? '').trim().toLowerCase();

    if (normalized.includes('error')) {
      return 'error';
    }

    if (normalized.includes('advertencia') || normalized.includes('warning')) {
      return 'warning';
    }

    return 'other';
  }

  // =========================================================
  // INCIDENCIAS FILTRADAS
  // =========================================================

  get filteredIssues(): ValidationIssue[] {
    const search = this.issueSearch.trim().toLowerCase();

    return this.issues.filter((issue) => {
      const matchesSearch =
        !search ||
        [
          issue.nombre_archivo,
          issue.hoja,
          issue.columna,
          issue.valor ?? '',
          issue.mensaje,
          String(issue.fila),
        ].some((value) => String(value).toLowerCase().includes(search));

      const type = this.getIssueType(issue.severidad);

      const matchesSeverity = this.issueSeverity === 'all' || type === this.issueSeverity;

      const matchesFile = !this.issueFile || issue.nombre_archivo === this.issueFile;

      const matchesColumn = !this.issueColumn || issue.columna === this.issueColumn;

      return matchesSearch && matchesSeverity && matchesFile && matchesColumn;
    });
  }

  // =========================================================
  // LIMPIEZA DE FILTROS DE INCIDENCIAS
  // =========================================================

  clearIssueFilters(): void {
    this.issueSearch = '';
    this.issueSeverity = 'all';
    this.issueFile = '';
    this.issueColumn = '';
  }

  // =========================================================
  // CONTADORES DE INCIDENCIAS
  // =========================================================

  countIssues(type: 'error' | 'warning'): number {
    return this.issues.filter((issue) => this.getIssueType(issue.severidad) === type).length;
  }

  // =========================================================
  // TRADUCCIÓN DE ESTADOS
  // =========================================================

  getStatusLabel(status: string | undefined | null): string {
    if (!status) {
      return 'No disponible';
    }

    const statusLabels: Record<string, string> = {
      COMPLETADO: 'Completado',
      COMPLETADO_CON_OBSERVACIONES: 'Completado con observaciones',
      COMPLETADO_PARCIAL: 'Completado parcialmente',
      FALLIDO: 'Fallido',
      PENDIENTE: 'Pendiente',
      PROCESANDO: 'Procesando',
    };

    return statusLabels[status] ?? status;
  }

  // =========================================================
  // FILTRO DE FECHA
  // =========================================================

  searchDate = '';

  calendarOpen = false;

  calendarView: 'days' | 'monthYear' = 'days';

  calendarMonth = new Date(new Date().getFullYear(), new Date().getMonth(), 1);

  readonly calendarMonths = [
    { value: 0, label: 'Ene' },
    { value: 1, label: 'Feb' },
    { value: 2, label: 'Mar' },
    { value: 3, label: 'Abr' },
    { value: 4, label: 'May' },
    { value: 5, label: 'Jun' },
    { value: 6, label: 'Jul' },
    { value: 7, label: 'Ago' },
    { value: 8, label: 'Sep' },
    { value: 9, label: 'Oct' },
    { value: 10, label: 'Nov' },
    { value: 11, label: 'Dic' },
  ];

  readonly calendarWeekdays = ['dom', 'lun', 'mar', 'mié', 'jue', 'vie', 'sáb'];

  get calendarMonthLabel(): string {
    const month = this.calendarMonth.toLocaleDateString('es-CO', {
      month: 'long',
    });
    const year = this.calendarMonth.getFullYear();
    return `${month} ${year}`;
  }

  get calendarDays(): Array<{
    dateKey: string;
    dayNumber: number;
    isCurrentMonth: boolean;
    isToday: boolean;
    isSelected: boolean;
    ariaLabel: string;
  }> {
    const year = this.calendarMonth.getFullYear();
    const month = this.calendarMonth.getMonth();
    const firstWeekday = new Date(year, month, 1).getDay();
    const gridStart = new Date(year, month, 1 - firstWeekday);
    const todayKey = this.toDateKey(new Date());

    return Array.from({ length: 42 }, (_, index) => {
      const date = new Date(gridStart.getFullYear(), gridStart.getMonth(), gridStart.getDate() + index);
      const dateKey = this.toDateKey(date);
      return {
        dateKey,
        dayNumber: date.getDate(),
        isCurrentMonth: date.getMonth() === month,
        isToday: dateKey === todayKey,
        isSelected: dateKey === this.searchDate,
        ariaLabel: date.toLocaleDateString('es-CO', {
          weekday: 'long', day: 'numeric', month: 'long', year: 'numeric',
        }),
      };
    });
  }

  private toDateKey(date: Date): string {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
  }

  formatSelectedDate(): string {
    if (!this.searchDate) return '';
    const [year, month, day] = this.searchDate.split('-').map(Number);
    return new Date(year, month - 1, day).toLocaleDateString('es-CO', {
      day: '2-digit', month: '2-digit', year: 'numeric',
    });
  }

  toggleCalendar(): void {
    this.calendarOpen = !this.calendarOpen;
    if (this.calendarOpen) {
      this.calendarView = 'days';
      const baseDate = this.searchDate
        ? new Date(`${this.searchDate}T12:00:00`)
        : new Date();
      this.calendarMonth = new Date(baseDate.getFullYear(), baseDate.getMonth(), 1);
    }
  }

  openMonthYearPicker(): void {
    this.calendarView = 'monthYear';
  }

  closeMonthYearPicker(): void {
    this.calendarView = 'days';
  }

  selectCalendarMonth(month: number): void {
    this.calendarMonth = new Date(this.calendarMonth.getFullYear(), month, 1);
    this.calendarView = 'days';
  }

  setCalendarYear(event: Event): void {
    const input = event.target as HTMLInputElement;
    const year = Number(input.value);
    if (!Number.isInteger(year) || year < 1900 || year > 2100) {
      input.value = String(this.calendarMonth.getFullYear());
      return;
    }
    this.calendarMonth = new Date(year, this.calendarMonth.getMonth(), 1);
  }

  changeCalendarMonth(offset: number): void {
    this.calendarMonth = new Date(
      this.calendarMonth.getFullYear(),
      this.calendarMonth.getMonth() + offset,
      1,
    );
  }

  changeCalendarYear(offset: number): void {
    this.calendarMonth = new Date(
      this.calendarMonth.getFullYear() + offset,
      this.calendarMonth.getMonth(),
      1,
    );
  }

  @HostListener('document:click', ['$event'])
  onDocumentClick(event: MouseEvent): void {
    const target = event.target;
    if (target instanceof Node && !this.dateFilter?.nativeElement.contains(target)) {
      this.calendarOpen = false;
    }
  }

  selectCalendarDate(dateKey: string): void {
    this.searchDate = dateKey;
    this.calendarView = 'days';
    // Mantener el calendario abierto para permitir cambiar la fecha
    // varias veces. Se cerrará al hacer clic fuera del selector.
  }

  selectToday(): void {
    const today = new Date();
    this.searchDate = this.toDateKey(today);
    this.calendarMonth = new Date(today.getFullYear(), today.getMonth(), 1);
    this.calendarView = 'days';
    this.calendarOpen = false;
  }

  // =========================================================
  // ESTADOS DE LA INTERFAZ
  // =========================================================

  isLoading = false;

  isLoadingIssues = false;

  errorMessage = '';

  // =========================================================
  // INICIALIZACIÓN
  // =========================================================

  ngOnInit(): void {
    void this.loadHistory();
  }

  // =========================================================
  // VALIDACIONES FILTRADAS POR FECHA
  // =========================================================

  get filteredValidations(): LocalValidationRecord[] {
    if (!this.searchDate) {
      return this.validations;
    }

    return this.validations.filter((validation) => {
      const date = new Date(validation.savedAt);

      if (Number.isNaN(date.getTime())) {
        return false;
      }

      const year = date.getFullYear();

      const month = String(date.getMonth() + 1).padStart(2, '0');

      const day = String(date.getDate()).padStart(2, '0');

      const recordDate = `${year}-${month}-${day}`;

      return recordDate === this.searchDate;
    });
  }

  // =========================================================
  // CAMBIO DE FECHA
  // =========================================================

  // =========================================================
  // LIMPIEZA DE FECHA
  // =========================================================

  clearDateFilter(): void {
    this.searchDate = '';
    this.calendarOpen = false;
  }

  // =========================================================
  // CARGA DEL HISTORIAL
  // =========================================================

  async loadHistory(): Promise<void> {
    this.isLoading = true;

    this.errorMessage = '';

    this.cdr.detectChanges();

    try {
      const allValidations = await this.historyService.getAll();

      // Aplicamos el filtro según el módulo de la ruta.
      this.validations = allValidations
        .map((validation) => this.filterValidationByModule(validation))
        .filter((validation): validation is LocalValidationRecord => validation !== null);

      const selectedId = this.route.snapshot.queryParamMap.get('id');
      this.openedFromDashboard = this.route.snapshot.queryParamMap.get('origen') === 'dashboard';

      // Apertura desde Dashboard.
      if (selectedId) {
        const requestedValidation = this.validations.find(
          (validation) => validation.id === selectedId,
        );

        if (requestedValidation) {
          this.selectedValidation = requestedValidation;

          this.issues = requestedValidation.issues ?? [];

          this.clearIssueFilters();

          console.log(
            '[HISTORY] Validación abierta:',
            selectedId,
            'Módulo:',
            this.modulo ?? 'general',
          );
        } else {
          console.warn('[HISTORY] La validación no pertenece al módulo actual:', selectedId);
        }
      }

      console.log(
        '[HISTORY] Registros recuperados:',
        this.validations.length,
        'Módulo:',
        this.modulo ?? 'general',
      );

      // Actualizamos el registro seleccionado.
      if (this.selectedValidation && !selectedId) {
        const updatedRecord = this.validations.find(
          (item) => item.id === this.selectedValidation?.id,
        );

        this.selectedValidation = updatedRecord ?? null;

        this.issues = updatedRecord?.issues ?? [];
      }
    } catch (error) {
      console.error('[HISTORY] Error consultando IndexedDB:', error);

      this.errorMessage = 'No fue posible recuperar el historial almacenado en este navegador.';
    } finally {
      this.isLoading = false;

      this.cdr.detectChanges();

      if (this.selectedValidation) {
        this.scrollToDetail();
      }
    }
  }

  // =========================================================
  // CONSULTA DEL DETALLE
  // =========================================================

  viewDetails(validation: LocalValidationRecord): void {
    this.selectedValidation = validation;

    this.issues = validation.issues ?? [];

    this.isLoadingIssues = false;

    this.errorMessage = '';

    this.clearIssueFilters();

    console.log('[HISTORY] Detalle consultado:', validation.id);

    this.scrollToDetail();
  }

  // =========================================================
  // DESPLAZAMIENTO HASTA EL DETALLE
  // =========================================================

  private scrollToDetail(): void {
    this.cdr.detectChanges();

    requestAnimationFrame(() => {
      const detailElement = this.historyDetail?.nativeElement;

      const scrollContainer = document.querySelector('.page-content') as HTMLElement | null;

      if (!detailElement || !scrollContainer) {
        console.warn('[HISTORY] No se encontró el detalle o el contenedor scroll.');

        return;
      }

      const containerRect = scrollContainer.getBoundingClientRect();

      const detailRect = detailElement.getBoundingClientRect();

      const offset = 20;

      const targetPosition =
        scrollContainer.scrollTop + detailRect.top - containerRect.top - offset;

      scrollContainer.scrollTo({
        top: Math.max(0, targetPosition),
        behavior: 'smooth',
      });
    });
  }

  // =========================================================
  // DESPLAZAMIENTO AL HISTORIAL
  // =========================================================

  scrollToHistoryTop(): void {
    const element = this.historyTop?.nativeElement;

    const scrollContainer = document.querySelector('.page-content') as HTMLElement | null;

    if (!element || !scrollContainer) {
      return;
    }

    const containerRect = scrollContainer.getBoundingClientRect();

    const elementRect = element.getBoundingClientRect();

    const targetPosition = scrollContainer.scrollTop + elementRect.top - containerRect.top - 20;

    scrollContainer.scrollTo({
      top: Math.max(0, targetPosition),
      behavior: 'smooth',
    });
  }

  // =========================================================
  // REGRESAR AL ORIGEN DEL DETALLE
  // =========================================================

  /**
   * Si el detalle se abrió desde Actividad reciente, vuelve al dashboard.
   * Si se abrió desde el historial, conserva el comportamiento de volver
   * a la lista y desplaza la vista hasta el inicio del historial.
   */
  returnToOrigin(): void {
    if (this.openedFromDashboard) {
      void this.router.navigate(['/']);
      return;
    }

    this.selectedValidation = null;
    this.issues = [];
    this.isLoadingIssues = false;

    // Quitar el id de la URL para que al recargar no vuelva a abrir el detalle.
    void this.router.navigate([], {
      relativeTo: this.route,
      queryParams: { id: null, origen: null },
      queryParamsHandling: 'merge',
      replaceUrl: true,
    });

    this.cdr.detectChanges();
    this.scrollToHistoryTop();
  }

  // =========================================================
  // DESCARGA DEL REPORTE
  // =========================================================

  downloadReport(validation: LocalValidationRecord): void {
    if (!validation.report?.blob) {
      this.errorMessage = 'Esta validación no tiene un reporte consolidado almacenado.';

      return;
    }

    this.downloadStoredFile(validation.report, `reporte_validacion_${validation.id}.xlsx`);
  }

  // =========================================================
  // DESCARGA DE ARCHIVO MARCADO
  // =========================================================

  downloadMarkedFile(validation: LocalValidationRecord, filename: string): void {
    const file = validation.generatedFiles?.find((item) => item.name === filename);

    if (!file) {
      this.errorMessage = `No se encontró el archivo marcado: ${filename}`;

      return;
    }

    this.downloadStoredFile(file, file.name);
  }

  // =========================================================
  // DESCARGA DE ARCHIVO ORIGINAL
  // =========================================================

  downloadOriginalFile(validation: LocalValidationRecord, filename: string): void {
    const file = validation.originalFiles?.find((item) => item.name === filename);

    if (!file) {
      this.errorMessage = `No se encontró el archivo original: ${filename}`;

      return;
    }

    this.downloadStoredFile(file, file.name);
  }

  // =========================================================
  // DESCARGA GENÉRICA
  // =========================================================

  private downloadStoredFile(file: StoredValidationFile, filename: string): void {
    try {
      const url = window.URL.createObjectURL(file.blob);

      const link = document.createElement('a');

      link.href = url;

      link.download = filename;

      document.body.appendChild(link);

      link.click();

      link.remove();

      window.setTimeout(() => {
        window.URL.revokeObjectURL(url);
      }, 1000);
    } catch (error) {
      console.error('[HISTORY] Error descargando archivo:', error);

      this.errorMessage = 'No fue posible descargar el archivo almacenado.';
    }
  }

  // =========================================================
  // FORMATO DE FECHAS
  // =========================================================

  formatDate(value: string | undefined | null): string {
    if (!value) {
      return 'Fecha no disponible';
    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
      return 'Fecha no válida';
    }

    return date.toLocaleString('es-CO', {
      dateStyle: 'short',
      timeStyle: 'short',
    });
  }
}
