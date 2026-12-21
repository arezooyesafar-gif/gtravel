# Country tour initial render on IIS

This update starts the existing layout and Bootstrap stylesheets earlier on country tour pages. It uses the same candidate list for preloading and displaying each cover. The original source is available for large or high-density screens. The installer prepares the responsive image cache before activating the template and saves the previous template under `GTravel-backups`.

Extract `GTravel-CountryTour-Render-IIS.zip` on the IIS server. Run `Update-CountryTourRender.ps1 -Check` in Administrator PowerShell. Run the same script without `-Check` to install and recycle the `new` application pool.

After installation, run a new mobile and desktop PageSpeed test on the same country tour URL. Use several runs to compare Speed Index and LCP.
