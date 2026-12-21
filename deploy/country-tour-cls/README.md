# Country tour carousel stability on IIS

This update reserves the city carousel row before Owl Carousel initializes. It also keeps the row in place if the carousel stylesheet arrives after the script. It applies to country tour listings that have a city carousel.

Extract `GTravel-CountryTour-CLS-IIS.zip` on the IIS server. In an Administrator PowerShell session, run `Update-CountryTourCLS.ps1 -Check` from the extracted folder. Run the same script without `-Check` to install. The installer backs up the active `all-tour.html` template in `GTravel-backups` under the administrator's profile and recycles the `new` application pool.

After installation, run a new desktop and mobile PageSpeed test on a country tour page. In Lighthouse, review Cumulative Layout Shift and its layout shift culprits.
