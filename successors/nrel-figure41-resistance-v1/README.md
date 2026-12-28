# Resistance electricity shown in Figure 41

This study digitizes the eleven all-electric panels of Figure 41 in
Winkler and Ramaraj's field report. The source is PDF page 72, printed
page 57. The downloaded PDF's hash is pinned. The compressed input
contains the original RGB PPM streams extracted with
`pdfimages -f 72 -l 72 84745.pdf panel`, in the site order recorded in the
protocol. The figure panels were visually matched to their site titles.
[Official report](https://doi.org/10.2172/1973090)

The dark plot borders and temperature ticks give the controls. The
middle three columns of each displayed five-degree bin supply the
vertical spans of the blue heating-mode and orange defrost-mode
components. Each component's reported interval allows one, two or three
pixels of height error. The scale allows one pixel of error in the
distance between the horizontal borders. A component with zero visible
rows receives the same allowance for a subpixel bar. These are geometric
digitization sensitivities.

The plotted heating-mode subtotal is compared with Table 11.
Because the figure spans only −5 to 55 °F, a discrepancy is retained
as a coverage or accounting diagnostic. The calculated figure ratio
is the defrost share of resistance electricity **visible in the plot**.
The table comparison treats the visible defrost resistance lower
bound as part of the reported reverse-cycle electricity, provided the
two sources refer to the same mode and monitoring scope. Unplotted
resistance may contribute up to the remainder of the reported
reverse-cycle electricity. This yields a conservative conditional
interval for the resistance share of the three reported electricity
categories.

An independent audit traverses the pixel rows to reconstruct the bar
spans, enumerates feasible electricity-allocation corners, and verifies
all pairwise comparisons against the frozen runtime orders.
The gas-backup site is outside Figure 41. The hourly CSV requests
returned HTTP 400 or could not be read, so this study uses the published
figure and table. Separate post-defrost recovery, net delivered heat,
and whole-season representativeness require other evidence.
