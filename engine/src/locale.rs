//! The regional settings the program follows (S6-32): the decimal and thousands separators,
//! the order dates are typed in, the short date shown for the built-in date formats, and the
//! currency symbol typed amounts take. Files stay region-neutral: format codes and formulas
//! are stored as the original stores them, and only what is typed and shown follows the region.

use std::cell::RefCell;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum DateOrder {
    Mdy,
    Dmy,
    Ymd,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Locale {
    pub decimal: char,
    pub group: char,
    pub date_order: DateOrder,
    /// the short date the built-in date format (m/d/yyyy, number format 14) shows as
    pub short_date: String,
    /// "$", "€", "£"...
    pub currency: String,
    pub currency_before: bool,
    pub currency_space: bool,
}

impl Default for Locale {
    fn default() -> Self {
        Locale { decimal: '.', group: ',', date_order: DateOrder::Mdy, short_date: "m/d/yyyy".into(), currency: "$".into(), currency_before: true, currency_space: false }
    }
}

thread_local! {
    static CURRENT: RefCell<Locale> = RefCell::new(Locale::default());
}

pub fn get() -> Locale {
    CURRENT.with(|c| c.borrow().clone())
}

pub fn with<R>(f: impl FnOnce(&Locale) -> R) -> R {
    CURRENT.with(|c| f(&c.borrow()))
}

pub fn set(l: Locale) {
    CURRENT.with(|c| *c.borrow_mut() = l);
    crate::numfmt::clear_cache();
}

pub fn is_default() -> bool {
    with(|l| *l == Locale::default())
}

/// Marks number formatting writes for the decimal point and the thousands separator; they
/// become the region's characters at the end, so literal text in a format is left alone.
pub const DEC: char = '\u{E000}';
pub const GRP: char = '\u{E001}';

/// The currency formats typed amounts take ("$1,234.50" or "1.234,50 €").
pub fn currency_code(decimals: bool) -> String {
    with(|l| {
        let sym = format!("\"{}\"", l.currency.replace('"', ""));
        let num = if decimals { "#,##0.00" } else { "#,##0" };
        let sp = if l.currency_space { " " } else { "" };
        if l.currency == "$" && l.currency_before && !l.currency_space {
            return if decimals { crate::input::FMT_CURRENCY2.to_string() } else { crate::input::FMT_CURRENCY0.to_string() };
        }
        let pos = if l.currency_before { format!("{}{}{}", sym, sp, num) } else { format!("{}{}{}", num, sp, sym) };
        let neg = if l.currency_before { format!("[Red]-{}{}{}", sym, sp, num) } else { format!("[Red]-{}{}{}", num, sp, sym) };
        format!("{};{}", pos, neg)
    })
}

/// A number written with the region's decimal separator (=""&1.5 is "1,5" in the Netherlands).
pub fn num_text(v: f64) -> String {
    let t = crate::numfmt::num_to_text(v);
    with(|l| if l.decimal == '.' { t } else { t.replace('.', &l.decimal.to_string()) })
}

/// A number the user typed in the region's form, as the file keeps it: "2,5" is "2.5" in the
/// file (OOXML stores dot decimals, SR-12). Plain numbers, percentages and amounts with the
/// currency symbol become the number they stand for; anything else (text, formulas, dates) is
/// left as it is.
pub fn value_to_file(t: &str) -> String {
    let s = t.trim();
    if s.is_empty() || s.starts_with('=') {
        return t.to_string();
    }
    match crate::input::parse_plain(s) {
        Some((v, _)) if v.is_finite() => crate::numfmt::num_to_text(v),
        _ => t.to_string(),
    }
}

/// A plain number as the file keeps it ("2.5"), or None.
pub fn file_number(t: &str) -> Option<f64> {
    let s = t.trim();
    if s.is_empty() || !s.chars().all(|c| c.is_ascii_digit() || matches!(c, '.' | '-' | '+' | 'e' | 'E')) {
        return None;
    }
    s.parse::<f64>().ok().filter(|v| v.is_finite())
}

/// A number kept in the file ("2.5") as the region shows and types it ("2,5"); anything else
/// is left as it is. The way back is value_to_file.
pub fn value_to_region(t: &str) -> String {
    if with(|l| l.decimal == '.') || !t.contains('.') {
        return t.to_string();
    }
    match file_number(t) {
        Some(v) => num_text(v),
        None => t.to_string(),
    }
}
