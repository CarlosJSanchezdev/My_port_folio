import { CommonModule, isPlatformBrowser } from '@angular/common';
import { Component, Inject, OnInit, PLATFORM_ID } from '@angular/core';
import { RouterModule } from '@angular/router';
import { BlogPost, BlogService } from '../services/blog.service';

interface Article {
  slug: string;
  title: string;
  summary: string;
  date: string | null;
  category: string;
  tags: string[];
  readTime: string;
}

const CATEGORIES = ['Todos', 'Frontend', 'Backend', 'Mobile', 'DevOps', 'AI'];

@Component({
  selector: 'app-blog',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './blog.component.html',
  styleUrls: ['./blog.component.css'],
})
export class BlogComponent implements OnInit {
  articles: Article[] = [];
  filteredArticles: Article[] = [];
  selectedCategory = 'Todos';
  categories = CATEGORIES;
  loading = true;
  error = '';

  constructor(
    @Inject(PLATFORM_ID) private platformId: Object,
    private blogService: BlogService
  ) {}

  ngOnInit() {
    if (isPlatformBrowser(this.platformId)) {
      this.loadPosts();
    } else {
      this.loading = false;
    }
  }

  loadPosts() {
    this.loading = true;
    this.error = '';
    this.blogService.getPosts(true).subscribe({
      next: posts => {
        this.articles = posts.map(post => this.mapArticle(post));
        this.filterByCategory(this.selectedCategory);
        this.loading = false;
      },
      error: () => {
        this.error = 'No se pudieron cargar los artículos.';
        this.loading = false;
      },
    });
  }

  filterByCategory(category: string) {
    this.selectedCategory = category;
    this.filteredArticles = category === 'Todos'
      ? this.articles
      : this.articles.filter(article => article.category === category);
  }

  trackBySlug(_index: number, article: Article) {
    return article.slug;
  }

  private mapArticle(post: BlogPost): Article {
    return {
      slug: post.slug,
      title: post.title,
      summary: post.excerpt,
      date: post.published_at ? this.formatDate(post.published_at) : null,
      category: this.getCategoryFromTags(post.tags ?? []),
      tags: post.tags ?? [],
      readTime: `${post.read_time} min de lectura`,
    };
  }

  private formatDate(value: string): string {
    return new Intl.DateTimeFormat('es-CO', {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
    }).format(new Date(value));
  }

  private getCategoryFromTags(tags: string[]): string {
    const values = tags.map(tag => tag.toLowerCase());
    if (values.some(tag => tag.includes('react native') || tag.includes('flutter') || tag.includes('mobile'))) {
      return 'Mobile';
    }
    if (values.some(tag => tag.includes('python') || tag.includes('fastapi') || tag.includes('flask') || tag.includes('sql'))) {
      return 'Backend';
    }
    if (values.some(tag => tag.includes('angular') || tag.includes('react') || tag.includes('typescript') || tag.includes('css'))) {
      return 'Frontend';
    }
    if (values.some(tag => tag.includes('git') || tag.includes('devops') || tag.includes('docker'))) {
      return 'DevOps';
    }
    if (values.some(tag => tag.includes('ai') || tag.includes('openai') || tag.includes('gpt'))) {
      return 'AI';
    }
    return 'Frontend';
  }
}
