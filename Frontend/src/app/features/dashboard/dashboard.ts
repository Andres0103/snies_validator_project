
import { Component, OnInit, inject, ChangeDetectorRef } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ValidationHistoryService } from '../../core/services/validation-history.service';
import { LocalValidationRecord } from '../../core/models/validation-history.model';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [RouterLink],
  templateUrl: './dashboard.html',
  styleUrl: './dashboard.scss',
})
export class Dashboard implements OnInit {
  // =========================================================
  // SERVICIOS
  // =========================================================

  private historyService = inject(ValidationHistoryService);
  private cdr = inject(ChangeDetectorRef);

  // =========================================================
  // DATOS DEL DASHBOARD
  // =========================================================

  validations: LocalValidationRecord[] = [];

  visibleValidationsCount = 5;

  isLoading = false;

  errorMessage = '';

  // =========================================================
  // INDICADORES
  // =========================================================

  /**
   * Cantidad total de procesos registrados.
   */
  get totalProcesses(): number {
    return this.validations.length;
  }

  /**
   * Cantidad de procesos completados correctamente.
   */
  get completedProcesses(): number {
    return this.validations.filter(
      (validation) => validation.estado === 'COMPLETADO',
    ).length;
  }

  /**
   * Cantidad de procesos que requieren revisión.
   */
  get processesWithObservations(): number {
    return this.validations.filter(
      (validation) =>
        validation.estado === 'COMPLETADO_CON_OBSERVACIONES' ||
        validation.estado === 'COMPLETADO_PARCIAL',
    ).length;
  }

  // =========================================================
  // ACTIVIDAD RECIENTE
  // =========================================================

  /**
   * Devuelve las validaciones ordenadas desde la más reciente.
   * Inicialmente muestra cinco registros.
   */
  get recentValidations(): LocalValidationRecord[] {
    return [...this.validations]
      .sort((a, b) => {
        const dateA = new Date(a.savedAt).getTime();
        const dateB = new Date(b.savedAt).getTime();

        return dateB - dateA;
      })
      .slice(0, this.visibleValidationsCount);
  }

  /**
   * Indica si todavía existen validaciones por mostrar.
   */
  get hasMoreValidations(): boolean {
    return this.visibleValidationsCount < this.validations.length;
  }

  /**
   * Muestra cinco validaciones adicionales.
   */
  loadMoreValidations(): void {
    this.visibleValidationsCount = Math.min(
      this.visibleValidationsCount + 5,
      this.validations.length,
    );

    console.log(
      '[DASHBOARD] Validaciones visibles:',
      this.recentValidations.length,
      'de',
      this.validations.length,
    );
  }

  // =========================================================
  // IDENTIFICACIÓN DE PLANTILLAS
  // =========================================================

  /**
   * Obtiene las plantillas asociadas a una validación.
   *
   * Considera:
   * - plantilla: cuando existe una plantilla principal.
   * - plantillas: cuando el proceso contiene varias.
   * - archivos[].plantilla: plantilla identificada por archivo.
   *
   * Elimina duplicados y devuelve nombres legibles.
   */
  getTemplateLabel(validation: LocalValidationRecord): string {
    const templates = new Set<string>();

    if (validation.plantilla?.trim()) {
      templates.add(validation.plantilla.trim());
    }

    validation.plantillas?.forEach((template) => {
      if (template?.trim()) {
        templates.add(template.trim());
      }
    });

    validation.archivos?.forEach((file) => {
      if (file.plantilla?.trim()) {
        templates.add(file.plantilla.trim());
      }
    });

    if (templates.size === 0) {
      return 'Plantilla no identificada';
    }

    return Array.from(templates)
      .map((template) =>
        template
          .replace(/_/g, ' ')
          .toLowerCase()
          .replace(/\b\w/g, (letter) => letter.toUpperCase()),
      )
      .join(', ');
  }

  // =========================================================
  // NAVEGACIÓN AL HISTORIAL DEL MÓDULO
  // =========================================================

  /**
   * Determina el historial correspondiente a las plantillas del proceso.
   * Si una validación mezcla módulos, conserva el historial general para
   * no ocultar archivos ni incidencias de otros módulos.
   */
  getHistoryRoute(validation: LocalValidationRecord): string {
    const templates = new Set<string>();

    if (validation.plantilla) templates.add(validation.plantilla);
    validation.plantillas?.forEach((template) => {
      if (template) templates.add(template);
    });
    validation.archivos?.forEach((file) => {
      if (file.plantilla) templates.add(file.plantilla);
    });

    const extensionTemplates = new Set([
      'ACTIVIDAD_CULTURAL',
      'CONSULTORIA',
      'CURSOS',
      'EDUCACION_CONTINUA',
      'EVENTO_CULTURAL',
      'PROYECTOS_EXTENSION',
      'SERVICIOS_EXTENSION',
    ]);

    const sniesTemplates = new Set([
      'ADMITIDOS',
      'INSCRITO_PROGRAMA',
      'INSCRITOS_RELACION_INSCRITOS',
    ]);

    const resourceTemplates = new Set([
      'RECURSO_HISTORICO',
      'ACTIVIDAD_BIENESTAR',
    ]);

    const belongsTo = (catalog: Set<string>) =>
      [...templates].some((template) => catalog.has(template));

    const modules = [
      belongsTo(resourceTemplates) ? 'resources' : null,
      belongsTo(extensionTemplates) ? 'extension' : null,
      belongsTo(sniesTemplates) ? 'snies' : null,
    ].filter((module): module is string => module !== null);

    if (modules.length !== 1) {
      return '/history';
    }

    return `/${modules[0]}/history`;
  }

  // =========================================================
  // INICIALIZACIÓN
  // =========================================================

  ngOnInit(): void {
    void this.loadDashboard();
  }

  // =========================================================
  // CARGA DE INFORMACIÓN
  // =========================================================

  /**
   * Recupera las validaciones desde IndexedDB.
   */
  async loadDashboard(): Promise<void> {
    this.isLoading = true;
    this.errorMessage = '';

    this.cdr.detectChanges();

    try {
      this.validations = await this.historyService.getAll();

      console.log(
        '[DASHBOARD] Validaciones recuperadas:',
        this.validations.length,
      );

      console.log(
        '[DASHBOARD] Procesos completados:',
        this.completedProcesses,
      );

      console.log(
        '[DASHBOARD] Procesos con observaciones:',
        this.processesWithObservations,
      );

      console.log(
        '[DASHBOARD] Plantillas identificadas:',
        this.validations.map((validation) => ({
          id: validation.id,
          plantilla: this.getTemplateLabel(validation),
        })),
      );
    } catch (error) {
      console.error(
        '[DASHBOARD] Error recuperando las validaciones:',
        error,
      );

      this.errorMessage =
        'No fue posible recuperar la información del panel principal.';
    } finally {
      this.isLoading = false;
      this.cdr.detectChanges();
    }
  }

  // =========================================================
  // FORMATO DE FECHAS
  // =========================================================

  /**
   * Convierte una fecha en un formato legible.
   */
  formatDate(value: string): string {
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

  // =========================================================
  // FORMATO DE ESTADOS
  // =========================================================

  /**
   * Devuelve el texto que se mostrará para cada estado.
   */
  getStatusLabel(status: string): string {
    const labels: Record<string, string> = {
      PENDIENTE: 'Pendiente',
      PROCESANDO: 'Procesando',
      COMPLETADO: 'Completado',
      COMPLETADO_CON_OBSERVACIONES: 'Con observaciones',
      COMPLETADO_PARCIAL: 'Completado parcialmente',
      FALLIDO: 'Fallido',
    };

    return labels[status] ?? status;
  }
}
