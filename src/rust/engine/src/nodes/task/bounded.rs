// Copyright 2026 Pants project contributors (see CONTRIBUTORS.md).
// Licensed under the Apache License, Version 2.0 (see LICENSE).

use std::future::Future;

use futures::StreamExt;
use futures::stream::FuturesUnordered;

pub(super) async fn try_join_all_bounded<I, F, T, E>(futures: I, window: usize) -> Result<Vec<T>, E>
where
    I: IntoIterator<Item = F>,
    F: Future<Output = Result<T, E>>,
{
    // Pull the iterator lazily: a permit around an eagerly constructed future still
    // retains its cloned parameters and the entire suspended future in memory.
    assert!(window > 0);
    let mut requests = futures.into_iter().enumerate().fuse();
    let mut pending = FuturesUnordered::new();
    let mut results = Vec::new();
    loop {
        while pending.len() < window {
            let Some((index, future)) = requests.next() else {
                break;
            };
            pending.push(async move { (index, future.await) });
        }
        let Some((index, result)) = pending.next().await else {
            break;
        };
        results.push((index, result?));
    }
    results.sort_unstable_by_key(|(index, _)| *index);
    Ok(results.into_iter().map(|(_, value)| value).collect())
}

#[cfg(test)]
mod tests {
    use std::cell::Cell;
    use std::pin::pin;

    use futures::channel::oneshot;
    use futures::executor::block_on;
    use futures::future::{self, BoxFuture, FutureExt};

    use super::try_join_all_bounded;

    fn borrowed_request(value: &usize) -> BoxFuture<'_, Result<usize, ()>> {
        async move { Ok(*value) }.boxed()
    }

    fn join_borrowed(values: &[usize]) -> BoxFuture<'_, Result<Vec<usize>, ()>> {
        async move {
            let requests = values.iter().map(borrowed_request);
            try_join_all_bounded(requests, 2).await
        }
        .boxed()
    }

    #[test]
    fn borrowed_send_requests_produce_a_send_join() {
        let values = vec![1, 2, 3];
        assert_eq!(block_on(join_borrowed(&values)), Ok(values));
    }

    #[test]
    fn waiting_requests_are_not_constructed() {
        let constructed = Cell::new(0);
        let requests = (0..10_000).map(|_| {
            constructed.set(constructed.get() + 1);
            future::pending::<Result<(), ()>>()
        });
        let mut joined = pin!(try_join_all_bounded(requests, 4));
        assert!(joined.as_mut().now_or_never().is_none());
        assert_eq!(constructed.get(), 4);
    }

    #[test]
    fn results_keep_input_order_when_requests_finish_out_of_order() {
        let (first_tx, first_rx) = oneshot::channel::<usize>();
        let (second_tx, second_rx) = oneshot::channel::<usize>();
        let requests = [first_rx, second_rx]
            .into_iter()
            .map(|rx| async { rx.await });
        let mut joined = pin!(try_join_all_bounded(requests, 2));
        assert!(joined.as_mut().now_or_never().is_none());
        second_tx.send(2).unwrap();
        assert!(joined.as_mut().now_or_never().is_none());
        first_tx.send(1).unwrap();
        assert_eq!(block_on(joined), Ok(vec![1, 2]));
    }

    #[test]
    fn a_slow_first_request_does_not_hold_finished_requests_in_the_window() {
        let constructed = Cell::new(0);
        let (tx, rx) = oneshot::channel::<usize>();
        let mut first = Some(rx);
        let requests = (0..10).map(|index| {
            constructed.set(constructed.get() + 1);
            if index == 0 {
                let rx = first.take().unwrap();
                async { rx.await }.boxed_local()
            } else {
                future::ready(Ok(index)).boxed_local()
            }
        });
        let mut joined = pin!(try_join_all_bounded(requests, 2));
        assert!(joined.as_mut().now_or_never().is_none());
        assert_eq!(constructed.get(), 10);
        tx.send(0).unwrap();
        assert_eq!(block_on(joined).unwrap(), (0..10).collect::<Vec<_>>());
    }

    #[test]
    fn an_error_drops_the_remaining_requests_without_constructing_the_tail() {
        let constructed = Cell::new(0);
        let requests = (0..10_000).map(|index| {
            constructed.set(constructed.get() + 1);
            future::ready(if index == 0 { Err("failed") } else { Ok(index) })
        });
        assert_eq!(block_on(try_join_all_bounded(requests, 4)), Err("failed"));
        assert_eq!(constructed.get(), 4);
    }

    #[test]
    fn nested_groups_have_independent_windows() {
        let requests = (0..3).map(|outer| async move {
            try_join_all_bounded(
                (0..3).map(|inner| future::ready(Ok::<_, ()>((outer, inner)))),
                1,
            )
            .await
        });
        assert_eq!(
            block_on(try_join_all_bounded(requests, 1)).unwrap(),
            vec![
                vec![(0, 0), (0, 1), (0, 2)],
                vec![(1, 0), (1, 1), (1, 2)],
                vec![(2, 0), (2, 1), (2, 2)]
            ]
        );
    }

    #[test]
    fn empty_groups_finish() {
        assert_eq!(
            block_on(try_join_all_bounded(
                std::iter::empty::<future::Ready<Result<(), ()>>>(),
                4
            )),
            Ok(vec![])
        );
    }
}
