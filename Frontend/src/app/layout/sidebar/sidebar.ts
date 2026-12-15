import { Component, OnDestroy } from '@angular/core';
import {
  NavigationEnd,
  Router,
  RouterLink,
  RouterLinkActive,
} from '@angular/router';
import { Subscription, filter } from 'rxjs';

@Component({
  selector: 'app-sidebar',
  standalone: true,
  imports: [RouterLink, RouterLinkActive],
  templateUrl: './sidebar.html',
  styleUrl: './sidebar.scss',
})
export class Sidebar implements OnDestroy {
  extensionExpanded = false;
  resourcesExpanded = false;
  sniesExpanded = false;

  private readonly routerSubscription: Subscription;

  constructor(private router: Router) {
    this.updateExpandedSections(this.router.url);

    this.routerSubscription = this.router.events
      .pipe(filter((event): event is NavigationEnd => event instanceof NavigationEnd))
      .subscribe((event) => this.updateExpandedSections(event.urlAfterRedirects));
  }

  ngOnDestroy(): void {
    this.routerSubscription.unsubscribe();
  }

  toggleExtension(): void {
    this.extensionExpanded = !this.extensionExpanded;
  }

  toggleResources(): void {
    this.resourcesExpanded = !this.resourcesExpanded;
  }

  toggleSnies(): void {
    this.sniesExpanded = !this.sniesExpanded;
  }

  private updateExpandedSections(url: string): void {
    this.extensionExpanded = url.startsWith('/extension');
    this.resourcesExpanded = url.startsWith('/resources');
    this.sniesExpanded = url.startsWith('/snies');
  }
}
