import { CommonModule } from '@angular/common';
import {
  Component,
  ElementRef,
  EventEmitter,
  HostListener,
  Input,
  OnChanges,
  OnDestroy,
  Output,
  SimpleChanges,
  ViewChild,
} from '@angular/core';
import { FormsModule } from '@angular/forms';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-verification-modal',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './verification-modal.component.html',
  styleUrls: ['./verification-modal.component.css'],
})
export class VerificationModalComponent implements OnChanges, OnDestroy {
  @Input() isOpen = false;
  @Input() email = '';
  @Input() name = '';
  @Output() verified = new EventEmitter<void>();
  @Output() closed = new EventEmitter<void>();

  @ViewChild('dialog') private dialogRef?: ElementRef<HTMLElement>;
  @ViewChild('codeInput') private codeInputRef?: ElementRef<HTMLInputElement>;

  code = '';
  isVerifying = false;
  errorMessage = '';
  timeRemaining = 600;
  canResend = false;
  resendTimer = 60;

  private timerInterval?: ReturnType<typeof setInterval>;
  private resendInterval?: ReturnType<typeof setInterval>;
  private previouslyFocused: HTMLElement | null = null;

  constructor(private authService: AuthService) {}

  ngOnChanges(changes: SimpleChanges) {
    if (changes['isOpen']) {
      if (this.isOpen) {
        this.onOpen();
      } else {
        this.onClose();
      }
    }
  }

  ngOnDestroy() {
    this.clearTimers();
    this.unlockBodyScroll();
  }

  @HostListener('document:keydown', ['$event'])
  onKeydown(event: KeyboardEvent) {
    if (!this.isOpen) {
      return;
    }

    if (event.key === 'Escape') {
      event.preventDefault();
      this.close();
      return;
    }

    if (event.key === 'Tab') {
      this.trapFocus(event);
    }
  }

  formatTime(seconds: number): string {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  }

  onCodeInput() {
    this.errorMessage = '';
    this.code = this.code.replace(/[^A-Z0-9]/g, '').toUpperCase();
    if (this.code.length === 6) {
      this.verify();
    }
  }

  verify() {
    if (this.code.length !== 6 || this.isVerifying) {
      return;
    }

    this.isVerifying = true;
    this.errorMessage = '';

    this.authService.verifyCode(this.email, this.code, this.name).subscribe({
      next: () => {
        this.isVerifying = false;
        this.verified.emit();
        this.close();
      },
      error: err => {
        this.isVerifying = false;
        this.errorMessage = err.error?.error || 'No se pudo verificar el código.';
        this.code = '';
        this.focusCodeInput();
      },
    });
  }

  resendCode() {
    if (!this.canResend) {
      return;
    }

    this.authService.requestVerification(this.email, this.name).subscribe({
      next: response => {
        this.canResend = false;
        this.resendTimer = 60;
        this.timeRemaining = response.expires_in || 600;
        this.clearTimers();
        this.startTimer();
        this.startResendTimer();
        this.errorMessage = '';
        this.code = '';
        this.focusCodeInput();
      },
      error: err => {
        this.errorMessage = err.error?.error || 'No se pudo reenviar el código.';
      },
    });
  }

  close() {
    this.closed.emit();
  }

  private onOpen() {
    this.code = '';
    this.errorMessage = '';
    this.timeRemaining = 600;
    this.resendTimer = 60;
    this.canResend = false;
    this.previouslyFocused = document.activeElement instanceof HTMLElement
      ? document.activeElement
      : null;

    this.lockBodyScroll();
    this.clearTimers();
    this.startTimer();
    this.startResendTimer();
    this.focusCodeInput();
  }

  private onClose() {
    this.clearTimers();
    this.unlockBodyScroll();
    this.previouslyFocused?.focus();
    this.previouslyFocused = null;
  }

  private focusCodeInput() {
    window.setTimeout(() => this.codeInputRef?.nativeElement.focus(), 0);
  }

  private startTimer() {
    this.timerInterval = setInterval(() => {
      this.timeRemaining--;
      if (this.timeRemaining <= 0) {
        this.clearTimers();
        this.errorMessage = 'El código expiró. Solicita uno nuevo.';
      }
    }, 1000);
  }

  private startResendTimer() {
    this.resendInterval = setInterval(() => {
      this.resendTimer--;
      if (this.resendTimer <= 0) {
        this.canResend = true;
        clearInterval(this.resendInterval);
      }
    }, 1000);
  }

  private clearTimers() {
    if (this.timerInterval) {
      clearInterval(this.timerInterval);
      this.timerInterval = undefined;
    }
    if (this.resendInterval) {
      clearInterval(this.resendInterval);
      this.resendInterval = undefined;
    }
  }

  private trapFocus(event: KeyboardEvent) {
    const dialog = this.dialogRef?.nativeElement;
    if (!dialog) {
      return;
    }

    const focusable = Array.from(
      dialog.querySelectorAll<HTMLElement>('button:not([disabled]), input:not([disabled]), a[href]')
    ).filter(element => element.offsetParent !== null);

    if (focusable.length === 0) {
      return;
    }

    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    const active = document.activeElement;

    if (event.shiftKey && active === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && active === last) {
      event.preventDefault();
      first.focus();
    }
  }

  private lockBodyScroll() {
    document.body.style.overflow = 'hidden';
  }

  private unlockBodyScroll() {
    document.body.style.overflow = '';
  }
}
