# Country tour jQuery loading on IIS

This update defers jQuery on the `all-tour-country` route. The existing deferred menu and carousel scripts retain their order after jQuery. The update preserves any earlier template opt-in and backs up the shared head template before applying the change.

Extract `GTravel-CountryTour-JQuery-IIS.zip` on the IIS server. Run `Update-CountryTourJQuery.ps1 -Check` in Administrator PowerShell. Run the same script without `-Check` to install. It recycles the `new` application pool.

Open the source of a country tour page and verify that the jQuery script tag includes `defer`. Run PageSpeed on the same country tour URL to measure the effect on the live site.
