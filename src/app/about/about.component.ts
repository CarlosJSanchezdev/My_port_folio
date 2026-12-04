import { CommonModule, isPlatformBrowser } from '@angular/common';
import { Component, Inject, OnInit, PLATFORM_ID, signal } from '@angular/core';
import { RouterModule } from '@angular/router';
import { environment } from '../../environments/environment';
import { AuthService } from '../services/auth.service';
import { PERSONAL_INFO, SKILLS } from '../config/portfolio.config';

interface SkillCategory {
  name: string;
  skills: { name: string; icon: string; level: number }[];
}

@Component({
  selector: 'app-about',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './about.component.html',
  styleUrls: ['./about.component.css'],
})
export class AboutComponent implements OnInit {
  readonly stats = PERSONAL_INFO.stats;
  readonly accessLevel = signal<number>(1);
  readonly cvUrl = `${environment.apiUrl}/protected/cv`;

  readonly skillCategories: SkillCategory[] = [
    { name: 'Frontend', skills: SKILLS.frontend },
    { name: 'Backend', skills: SKILLS.backend },
    { name: 'Mobile', skills: SKILLS.mobile },
    { name: 'Herramientas', skills: SKILLS.tools },
  ];

  constructor(
    private authService: AuthService,
    @Inject(PLATFORM_ID) private platformId: Object
  ) {}

  ngOnInit() {
    if (isPlatformBrowser(this.platformId)) {
      this.authService.authStatus$.subscribe(status => {
        this.accessLevel.set(Number(status.access_level));
      });
    }
  }
}
