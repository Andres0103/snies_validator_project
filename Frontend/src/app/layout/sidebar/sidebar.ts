
import { Component } from '@angular/core';
import {
  Router,
  RouterLink,
  RouterLinkActive
} from '@angular/router';

@Component({
  selector: 'app-sidebar',
  standalone: true,
  imports: [
    RouterLink,
    RouterLinkActive
  ],
  templateUrl: './sidebar.html',
  styleUrl: './sidebar.scss'
})
export class Sidebar {

  extensionExpanded = false;
  sniesExpanded = false;

  constructor(private router: Router) {
    this.updateExpandedSections();
  }

  toggleExtension(): void {
    this.extensionExpanded = !this.extensionExpanded;
  }

  toggleSnies(): void {
    this.sniesExpanded = !this.sniesExpanded;
  }

  private updateExpandedSections(): void {
    const currentUrl = this.router.url;

    if (currentUrl.startsWith('/extension')) {
      this.extensionExpanded = true;
    }

    if (currentUrl.startsWith('/snies')) {
      this.sniesExpanded = true;
    }
  }
}
