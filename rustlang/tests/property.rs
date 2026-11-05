use proptest::prelude::*;
use rustlang_scaffold::add;

proptest! {
    #[test]
    fn addition_matches_wider_integer_arithmetic(left in any::<u64>(), right in any::<u64>()) {
        let wide = u128::from(left) + u128::from(right);
        let expected = u64::try_from(wide).ok();
        prop_assert_eq!(add(left, right), expected);
    }
}
