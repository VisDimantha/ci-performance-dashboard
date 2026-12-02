/**
 * Cultural Infusion Performance Dashboard API
 * Reads calculated outputs only from Dashboard_Calc.
 * No applicant-level records are exposed by this endpoint.
 */
const CONFIG = {
  SHEET_NAME: 'Dashboard_Calc',
  RANGES: {
    funnelSummary: 'A1:C9',
    executiveKpis: 'A11:D18',
    funnelChart: 'A20:B25',
    teamPerformance: 'A27:D36',
    sourceAnalysis: 'A39:D50'
  }
};

function doGet(e) {
  const expectedKey = PropertiesService.getScriptProperties().getProperty('DASHBOARD_API_KEY');
  const suppliedKey = e && e.parameter ? e.parameter.key : '';
  if (!expectedKey || suppliedKey !== expectedKey) {
    return jsonOutput({ ok: false, error: 'Unauthorized' });
  }

  try {
    const ss = SpreadsheetApp.getActiveSpreadsheet();
    const sheet = ss.getSheetByName(CONFIG.SHEET_NAME);
    if (!sheet) throw new Error('Sheet not found: ' + CONFIG.SHEET_NAME);

    const payload = {
      ok: true,
      spreadsheet: ss.getName(),
      sheet: CONFIG.SHEET_NAME,
      refreshedAt: new Date().toISOString(),
      funnelSummary: readRange(sheet, CONFIG.RANGES.funnelSummary),
      executiveKpis: readRange(sheet, CONFIG.RANGES.executiveKpis),
      funnelChart: readRange(sheet, CONFIG.RANGES.funnelChart),
      teamPerformance: readRange(sheet, CONFIG.RANGES.teamPerformance),
      sourceAnalysis: readRange(sheet, CONFIG.RANGES.sourceAnalysis)
    };
    return jsonOutput(payload);
  } catch (err) {
    return jsonOutput({ ok: false, error: String(err) });
  }
}

function readRange(sheet, a1Notation) {
  // getValues() returns evaluated formula results as numbers/strings/dates.
  return sheet.getRange(a1Notation).getValues().map(row =>
    row.map(value => value instanceof Date ? value.toISOString() : value)
  );
}

function jsonOutput(data) {
  return ContentService
    .createTextOutput(JSON.stringify(data))
    .setMimeType(ContentService.MimeType.JSON);
}

/** Run once from the Apps Script editor after changing the placeholder key. */
function setDashboardApiKey() {
  PropertiesService.getScriptProperties().setProperty(
    'DASHBOARD_API_KEY',
    'REPLACE_WITH_A_LONG_RANDOM_SECRET'
  );
}
