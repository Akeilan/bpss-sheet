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
