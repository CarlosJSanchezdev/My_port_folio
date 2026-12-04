import { Component } from '@angular/core';
import { RouterModule } from '@angular/router';

@Component({
  selector: 'app-not-found',
  standalone: true,
  imports: [RouterModule],
  template: `
    <div class="page not-found">
      <p class="eyebrow">Error 404</p>
      <h1>Esta página no existe.</h1>
      <p>El enlace puede estar roto o la página se movió. Puedes volver al inicio.</p>
      <a routerLink="/about" class="btn btn-primary">Ir al inicio</a>
    </div>
  `,
  styles: [`
    .not-found {
      max-width: 560px;
      padding: var(--space-9) 0;
    }
    .not-found h1 {
      font-size: clamp(2.5rem, 6vw, 4rem);
    }
    .not-found p {
      font-size: var(--text-lg);
      color: var(--ink-soft);
    }
  `],
})
export class NotFoundComponent {}
