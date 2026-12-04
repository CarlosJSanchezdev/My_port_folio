import { CommonModule, isPlatformBrowser } from '@angular/common';
import { Component, Inject, OnInit, PLATFORM_ID, signal } from '@angular/core';
import { FormBuilder, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { environment } from '../../environments/environment';
import { VerificationModalComponent } from '../components/verification-modal/verification-modal.component';
import { AuthService, OwnerInfo } from '../services/auth.service';
import { ContactService } from '../services/contact.service';

@Component({
  selector: 'app-contact',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, VerificationModalComponent],
  templateUrl: './contact.component.html',
  styleUrls: ['./contact.component.css'],
})
export class ContactComponent implements OnInit {
  readonly contactForm: FormGroup;
  readonly formMessage = signal('');
  readonly messageType = signal<'success' | 'error' | 'info'>('info');
  readonly isSubmitting = signal(false);
  readonly accessLevel = signal(1);
  readonly ownerInfo = signal<OwnerInfo[]>([]);
  readonly isVerificationModalOpen = signal(false);
  readonly verificationEmail = signal('');
  readonly verificationName = signal('');
  readonly cvUrl = `${environment.apiUrl}/protected/cv`;

  constructor(
    private fb: FormBuilder,
    private contactService: ContactService,
    private authService: AuthService,
    @Inject(PLATFORM_ID) private platformId: Object
  ) {
    this.contactForm = this.fb.group({
      name: ['', [Validators.required, Validators.minLength(2)]],
      email: ['', [Validators.required, Validators.email]],
      subject: ['', [Validators.required]],
      message: ['', [Validators.required, Validators.minLength(10)]],
    });
  }

  ngOnInit() {
    if (isPlatformBrowser(this.platformId)) {
      this.authService.authStatus$.subscribe(status => {
        this.accessLevel.set(Number(status.access_level));
        this.loadOwnerInfo();
      });
    }
  }

  loadOwnerInfo() {
    this.authService.getOwnerInfo().subscribe({
      next: response => {
        if (response.success) {
          this.ownerInfo.set(response.data);
        }
      },
      error: () => {
        this.ownerInfo.set([]);
      },
    });
  }

  openVerificationModal() {
    if (this.accessLevel() >= 2) {
      return;
    }

    const emailControl = this.contactForm.get('email');
    const nameControl = this.contactForm.get('name');

    if (emailControl?.valid && nameControl?.valid) {
      this.verificationEmail.set(emailControl.value);
      this.verificationName.set(nameControl.value);
      this.requestVerificationCode();
    } else {
      this.formMessage.set('Escribe tu nombre y email para poder verificarte.');
      this.messageType.set('info');
      emailControl?.markAsTouched();
      nameControl?.markAsTouched();
    }
  }

  requestVerificationCode() {
    this.isSubmitting.set(true);
    this.authService.requestVerification(this.verificationEmail(), this.verificationName()).subscribe({
      next: () => {
        this.isSubmitting.set(false);
        this.isVerificationModalOpen.set(true);
      },
      error: err => {
        this.isSubmitting.set(false);
        this.formMessage.set(err.error?.error || 'No se pudo enviar el código. Intenta de nuevo.');
        this.messageType.set('error');
      },
    });
  }

  onVerified() {
    this.formMessage.set('Verificación completada. Los datos de contacto ya están disponibles.');
    this.messageType.set('success');
    this.authService.checkAuthStatus().subscribe();
    window.setTimeout(() => this.formMessage.set(''), 6000);
  }

  closeVerificationModal() {
    this.isVerificationModalOpen.set(false);
  }

  onSubmit() {
    if (!this.contactForm.valid) {
      this.formMessage.set('Revisa los campos marcados antes de enviar.');
      this.messageType.set('error');
      Object.keys(this.contactForm.controls).forEach(key => {
        this.contactForm.get(key)?.markAsTouched();
      });
      return;
    }

    this.isSubmitting.set(true);
    this.formMessage.set('');

    this.contactService.sendMessage({
      name: this.contactForm.value.name,
      email: this.contactForm.value.email,
      subject: this.contactForm.value.subject || '',
      message: this.contactForm.value.message,
    }).subscribe({
      next: () => {
        this.formMessage.set('Mensaje enviado. Te responderé pronto.');
        this.messageType.set('success');
        this.isSubmitting.set(false);
        this.contactForm.reset();
        window.setTimeout(() => this.formMessage.set(''), 6000);
      },
      error: () => {
        this.formMessage.set('No se pudo enviar el mensaje. Escríbeme directamente a cjsatlas@hotmail.com.');
        this.messageType.set('error');
        this.isSubmitting.set(false);
      },
    });
  }
}
