import { Routes } from '@angular/router';
import { AboutComponent } from './about/about.component';
import { BlogComponent } from './blog/blog.component';
import { BlogDetailComponent } from './blog/blog-detail.component';
import { ContactComponent } from './contact/contact.component';
import { NotFoundComponent } from './not-found/not-found.component';
import { ProjectsComponent } from './projects/projects.component';

export const routes: Routes = [
  { path: '', redirectTo: '/about', pathMatch: 'full' },
  { path: 'about', component: AboutComponent, title: 'Sobre mí · Carlos Sánchez' },
  { path: 'projects', component: ProjectsComponent, title: 'Proyectos · Carlos Sánchez' },
  { path: 'blog', component: BlogComponent, title: 'Blog · Carlos Sánchez' },
  { path: 'blog/:slug', component: BlogDetailComponent },
  { path: 'contact', component: ContactComponent, title: 'Contacto · Carlos Sánchez' },
  { path: '**', component: NotFoundComponent, title: 'Página no encontrada · Carlos Sánchez' },
];
