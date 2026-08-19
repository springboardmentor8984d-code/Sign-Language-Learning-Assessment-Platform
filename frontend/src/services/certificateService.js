/**
 * Service for downloading official SignLearn AI Certificate PDFs.
 * Reuses existing JWT authentication and handles binary PDF responses.
 */

const API_BASE_URL = "http://127.0.0.1:8000";

/**
 * Downloads a certificate PDF for an authenticated user.
 * @param {string} certCode - Unique certificate identifier (e.g., SLAI-2026-XXXXXXXX)
 * @returns {Promise<boolean>} True if download succeeded, false otherwise
 */
export async function downloadCertificatePdf(certCode) {
    if (!certCode) {
        alert("Certificate not found.");
        return false;
    }

    const token = localStorage.getItem("token");
    if (!token) {
        alert("Your session has expired. Please log in again.");
        return false;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/certificates/${certCode}/pdf`, {
            method: "GET",
            headers: {
                "Authorization": `Bearer ${token}`
            }
        });

        if (response.ok) {
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement("a");
            a.href = url;
            a.download = `SignLearn_Certificate_${certCode}.pdf`;
            document.body.appendChild(a);
            a.click();
            a.remove();
            window.URL.revokeObjectURL(url);
            return true;
        }

        // Specific HTTP status handling
        const errJson = await response.json().catch(() => null);
        const detail = errJson?.detail || "";

        if (response.status === 401 || detail === "Not authenticated" || detail.toLowerCase().includes("token") || detail.toLowerCase().includes("user not found")) {
            alert("Your session has expired. Please log in again.");
        } else if (response.status === 403) {
            alert("You are not authorized to download this certificate.");
        } else if (response.status === 404) {
            alert("Certificate not found.");
        } else {
            console.error("Certificate download error response:", errJson);
            alert("Unable to download certificate. Please try again.");
        }
        return false;
    } catch (err) {
        console.error("Network or parsing error during certificate download:", err);
        alert("Unable to download certificate. Please try again.");
        return false;
    }
}
