// AC-S30-011 (REQ-S30-013) — stageMa 저장·복원·오염값 40 접기.
// 전역 하나(REQ-S30-014), localStorage 키는 AnalysisParamsContext.STAGE_MA_KEY.
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, act } from '@testing-library/react'
import React from 'react'
import {
  AnalysisParamsProvider,
  useAnalysisParams,
  STAGE_MA_KEY,
} from '../AnalysisParamsContext'

function StageMaConsumer(): React.ReactElement {
  const { stageMa, setStageMa } = useAnalysisParams()
  return (
    <div>
      <span data-testid="stage-ma">{String(stageMa)}</span>
      <button data-testid="set-30" onClick={() => setStageMa(30)}>30</button>
      <button data-testid="set-40" onClick={() => setStageMa(40)}>40</button>
    </div>
  )
}

describe('AC-S30-011 — stageMa 저장·복원·오염값 접기', () => {
  beforeEach(() => {
    window.localStorage.clear()
  })
  afterEach(() => {
    window.localStorage.clear()
  })

  it('기본값은 40이다(빈 localStorage)', () => {
    render(
      <AnalysisParamsProvider>
        <StageMaConsumer />
      </AnalysisParamsProvider>,
    )
    expect(screen.getByTestId('stage-ma').textContent).toBe('40')
  })

  it('setStageMa(30)은 localStorage에 30을 저장하고 화면에 반영한다', () => {
    render(
      <AnalysisParamsProvider>
        <StageMaConsumer />
      </AnalysisParamsProvider>,
    )
    act(() => {
      screen.getByTestId('set-30').click()
    })
    expect(screen.getByTestId('stage-ma').textContent).toBe('30')
    expect(window.localStorage.getItem(STAGE_MA_KEY)).toBe('30')
  })

  it('새 Provider 마운트 시 저장값(30)을 복원한다', () => {
    window.localStorage.setItem(STAGE_MA_KEY, '30')
    render(
      <AnalysisParamsProvider>
        <StageMaConsumer />
      </AnalysisParamsProvider>,
    )
    expect(screen.getByTestId('stage-ma').textContent).toBe('30')
  })

  it('오염값 35·abc는 40으로 접는다', () => {
    for (const dirty of ['35', 'abc']) {
      window.localStorage.clear()
      window.localStorage.setItem(STAGE_MA_KEY, dirty)
      const { unmount } = render(
        <AnalysisParamsProvider>
          <StageMaConsumer />
        </AnalysisParamsProvider>,
      )
      expect(screen.getByTestId('stage-ma').textContent).toBe('40')
      unmount()
    }
  })

  it('getItem이 예외를 던져도 40으로 동작한다', () => {
    const spy = vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('storage blocked')
    })
    render(
      <AnalysisParamsProvider>
        <StageMaConsumer />
      </AnalysisParamsProvider>,
    )
    expect(screen.getByTestId('stage-ma').textContent).toBe('40')
    spy.mockRestore()
  })

  it('setStageMa(40)은 localStorage에 40을 저장한다', () => {
    window.localStorage.setItem(STAGE_MA_KEY, '30')
    render(
      <AnalysisParamsProvider>
        <StageMaConsumer />
      </AnalysisParamsProvider>,
    )
    act(() => {
      screen.getByTestId('set-40').click()
    })
    expect(window.localStorage.getItem(STAGE_MA_KEY)).toBe('40')
    expect(screen.getByTestId('stage-ma').textContent).toBe('40')
  })
})
