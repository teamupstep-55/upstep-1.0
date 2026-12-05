// Google Apps Script Web App for sending UpStep emails over HTTPS from your Gmail account.
// Deploy at https://script.google.com -> New project -> Deploy -> New deployment -> Web app
// Execute as: Me | Who has access: Anyone
// Set WEBHOOK_SECRET below to match EMAIL_WEBHOOK_SECRET in Render Environment.

const WEBHOOK_SECRET = "CHANGE_ME_TO_A_LONG_RANDOM_SECRET";

function doPost(e) {
  try {
    const data = JSON.parse(e.postData.contents || "{}");
    if (WEBHOOK_SECRET && data.secret !== WEBHOOK_SECRET) {
      return jsonOut({ ok: false, error: "Unauthorized" });
    }
    if (!data.to || !data.subject) {
      return jsonOut({ ok: false, error: "Missing recipient or subject" });
    }



    const options = { name: "UpStep" };
    if (data.html) {
      options.htmlBody = data.html;
    }
    if (Array.isArray(data.attachments) && data.attachments.length > 0) {
      options.attachments = data.attachments.map(function (att) {
        const bytes = Utilities.base64Decode(att.content || "");
        return Utilities.newBlob(bytes, att.mime || "application/octet-stream", att.filename || "attachment");
      });
    }

    MailApp.sendEmail(data.to, data.subject, data.body || "", options);
    return jsonOut({ ok: true });
  } catch (err) {
    return jsonOut({ ok: false, error: String(err) });
  }
}

function jsonOut(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}
