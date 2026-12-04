import { CommonModule, isPlatformBrowser } from '@angular/common';
import { Component, Inject, OnInit, PLATFORM_ID } from '@angular/core';
import { PROJECTS } from '../config/portfolio.config';
import { Project, ProjectsService } from '../services/projects.service';

interface ProjectCard extends Project {
  imageFailed?: boolean;
}

interface CategoryFilter {
  value: string;
  label: string;
}

@Component({
  selector: 'app-projects',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './projects.component.html',
  styleUrls: ['./projects.component.css'],
})
export class ProjectsComponent implements OnInit {
  projects: ProjectCard[] = [];
  filteredProjects: ProjectCard[] = [];
  selectedCategory = 'all';
  isLoading = true;
  usingFallback = false;

  readonly filters: CategoryFilter[] = [
    { value: 'all', label: 'Todos' },
    { value: 'Web', label: 'Web' },
    { value: 'Mobile', label: 'Mobile' },
    { value: 'Backend', label: 'Backend' },
  ];

  constructor(
    private projectsService: ProjectsService,
    @Inject(PLATFORM_ID) private platformId: Object
  ) {}

  ngOnInit() {
    if (isPlatformBrowser(this.platformId)) {
      this.loadProjects();
    } else {
      this.applyProjects(PROJECTS as ProjectCard[]);
      this.isLoading = false;
    }
  }

  loadProjects() {
    this.isLoading = true;
    this.projectsService.getProjects().subscribe({
      next: projects => {
        this.applyProjects(projects as ProjectCard[]);
        this.usingFallback = false;
        this.isLoading = false;
      },
      error: () => {
        this.applyProjects(PROJECTS as ProjectCard[]);
        this.usingFallback = true;
        this.isLoading = false;
      },
    });
  }

  filterProjects(category: string) {
    this.selectedCategory = category;
    this.applyFilter();
  }

  onImageError(project: ProjectCard) {
    project.imageFailed = true;
  }

  trackByTitle(_index: number, project: ProjectCard) {
    return project.title;
  }

  private applyProjects(projects: ProjectCard[]) {
    this.projects = projects.map(project => ({ ...project, imageFailed: false }));
    this.applyFilter();
  }

  private applyFilter() {
    this.filteredProjects = this.selectedCategory === 'all'
      ? this.projects
      : this.projects.filter(project => project.category === this.selectedCategory);
  }
}
