//! Review fixes (SR-61): typed entries, raw sheets and shared strings, rounding of many digits.
use crate::book::Book;

fn blank() -> Book {
    Book::open("testdata/Blank.xlsx").unwrap()
}

#[test]
fn raw_sheet_keeps_its_shared_strings() {
    let mut b = blank();
    b.set_input(0, 0, 0, "zeta").unwrap();
    b.set_input(0, 1, 0, "alpha").unwrap();
    let s2 = b.insert_sheet(1, Some("Kept")).unwrap();
    b.set_input(s2, 0, 0, "alpha").unwrap();
    let mut r = Book::from_bytes(&b.to_bytes().unwrap()).unwrap();
    // the second sheet is kept as read (as one this could not read would be)
    let part = r.sheets[1].part.clone();
    let raw = r.file.parts.iter().find(|(n, _)| *n == part).unwrap().1.clone();
    r.sheets[1].raw_part = Some(raw);
    // the first sheet no longer holds "zeta": a rebuilt table would renumber "alpha"
    r.set_input(0, 0, 0, "").unwrap();
    let r2 = Book::from_bytes(&r.to_bytes().unwrap()).unwrap();
    assert_eq!(r2.input(1, 0, 0), "alpha");
    assert_eq!(r2.input(0, 1, 0), "alpha");
    assert_eq!(r2.input(0, 0, 0), "");
}

fn dutch() {
    let mut l = crate::locale::Locale::default();
    l.decimal = ',';
    l.group = '.';
    l.date_order = crate::locale::DateOrder::Dmy;
    l.short_date = "d-m-yyyy".into();
    l.currency = "€".into();
    crate::locale::set(l);
}

#[test]
fn typed_times_versions_and_date_times() {
    use crate::input::parse_number_text as p;
    for nl in [false, true] {
        if nl {
            dutch();
        }
        // a bare a/p or am/pm glued to a number is text; with a space (or a colon) it is a time
        for s in ["3a", "12p", "3pm", "12AM", "1:30a"] {
            assert!(p(s, false).is_none(), "{s} nl={nl}");
        }
        for (s, v) in [("3 a", 0.125), ("3 p", 0.625), ("3 PM", 0.625), ("1:30PM", 0.5625), ("1:30 p", 0.5625), ("12 am", 0.0)] {
            assert_eq!(p(s, false).map(|x| x.0), Some(v), "{s} nl={nl}");
        }
        // version numbers stay text
        for s in ["1.2.3", "2.6.10", "10.11.12", "1.2.3.4", "2.6.9"] {
            assert!(p(s, false).is_none(), "{s} nl={nl}");
        }
        // a date-time re-entered from the formula bar keeps its time, even shown as a date only
        let mut b = blank();
        b.set_input(0, 0, 0, "1/2/2026 15:04:05").unwrap();
        let want = b.value(0, 0, 0);
        b.set_number_format(0, &[crate::cellref::Rect::cell(0, 0)], "m/d/yyyy").unwrap();
        let e = b.input(0, 0, 0);
        b.set_input(0, 0, 0, &e).unwrap();
        assert_eq!(b.value(0, 0, 0), want, "edit text {e:?} nl={nl}");
    }
    // a four-digit year still makes a point date where the comma is the decimal sign
    assert_eq!(p("1.2.2026", false).map(|x| x.0), Some(46054.0));
    crate::locale::set(crate::locale::Locale::default());
}

#[test]
fn round_dir_past_thirteen_digits() {
    use crate::fns::math::round_dir as rd;
    // 15 significant digits, as the original keeps them
    assert_eq!(rd(12345678901234.5, 0.0, false), 12345678901234.0);
    assert_eq!(rd(12345678901234.5, 0.0, true), 12345678901235.0);
    assert_eq!(rd(-12345678901234.5, 0.0, true), -12345678901235.0);
    assert_eq!(rd(-12345678901234.5, 0.0, false), -12345678901234.0);
    assert_eq!(rd(123456789012345.0, -1.0, false), 123456789012340.0);
    assert_eq!(rd(1.23456789012345, 14.0, false), 1.23456789012345);
    assert_eq!(rd(1.23456789012345, 13.0, false), 1.2345678901234);
    assert_eq!(rd(1.23456789012345, 13.0, true), 1.2345678901235);
    assert_eq!(rd(1234567890123.45, 1.0, false), 1234567890123.4);
    assert_eq!(rd(1234567890123.41, 1.0, true), 1234567890123.5);
    assert_eq!(rd(0.1 * 3.0, 1.0, true), 0.3);
    assert_eq!(rd(3.14159, 2.0, true), 3.15);
    assert_eq!(rd(3.14159, 2.0, false), 3.14);
    assert_eq!(rd(31415.92654, -2.0, true), 31500.0);
    assert_eq!(rd(31415.92654, -2.0, false), 31400.0);
    assert_eq!(rd(0.0004, 2.0, true), 0.01);
    assert_eq!(rd(0.0004, 2.0, false), 0.0);
    assert_eq!(rd(5.0, -1.0, true), 10.0);
    assert_eq!(rd(1e300, -400.0, false), 0.0);
    assert_eq!(rd(1.5, 400.0, true), 1.5);
    assert_eq!(rd(-8.9, 0.0, false), -8.0);
    assert_eq!(rd(9.99999999999999e14, 0.0, true), 999999999999999.0);
}
