import { CommonModule } from '@angular/common';
import { Component, OnInit } from '@angular/core';
import { ActivatedRoute, RouterModule } from '@angular/router';
import { Title } from '@angular/platform-browser';
import { BlogPost, BlogService } from '../services/blog.service';

@Component({
  selector: 'app-blog-detail',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './blog-detail.component.html',
  styleUrls: ['./blog-detail.component.css'],
})
export class BlogDetailComponent implements OnInit {
  article: BlogPost | null = null;
  contentHtml = '';
  loading = true;
  error = '';
  copied = false;

  constructor(
    private route: ActivatedRoute,
    private blogService: BlogService,
    private title: Title
  ) {}

  ngOnInit() {
    const slug = this.route.snapshot.paramMap.get('slug');
    if (!slug) {
      this.error = 'Artículo no encontrado.';
      this.loading = false;
      return;
    }

    this.blogService.getPost(slug).subscribe({
      next: article => {
        this.article = article;
        this.contentHtml = this.renderContent(article.content);
        this.title.setTitle(`${article.title} · Carlos Sánchez`);
        this.loading = false;
      },
      error: () => {
        this.error = 'No se pudo cargar el artículo.';
        this.loading = false;
      },
    });
  }

  formatDate(value?: string): string | null {
    if (!value) {
      return null;
    }
    return new Intl.DateTimeFormat('es-CO', {
      day: 'numeric',
      month: 'long',
      year: 'numeric',
    }).format(new Date(value));
  }

  async copyLink() {
    try {
      await navigator.clipboard.writeText(window.location.href);
      this.copied = true;
      window.setTimeout(() => (this.copied = false), 2500);
    } catch {
      this.copied = false;
    }
  }

  private renderContent(content: string): string {
    const escaped = content
      .trim()
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');

    return escaped
      .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
      .split(/\n{2,}/)
      .map(block => `<p>${block.replace(/\n/g, '<br>')}</p>`)
      .join('');
  }
}
